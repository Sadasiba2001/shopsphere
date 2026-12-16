from decimal import Decimal
from unittest import mock

from django.core.cache import caches
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from src.common.catalog_cache import CATALOG_CACHE_ALIAS, catalog_cache
from src.inventory_app.models import Inventory
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.tests.helpers import create_stocked_product
from src.products_app.models import Product, ProductImage
from src.products_app.tests.helpers import (
    PRODUCTS_URL,
    ProductApiTestCase,
    create_category,
    my_product_url,
    product_detail_url,
)
from src.reviews_app.models import ProductReview
from src.shops_app.models import Shop
from src.shops_app.repositories.shop_repository import ShopRepository
from src.shops_app.tests.helpers import create_seller, create_shop

HOME_URL = reverse("catalog:home")
CARD_FIELDS = {
    "id",
    "name",
    "slug",
    "price",
    "discount_price",
    "effective_price",
    "in_stock",
    "average_rating",
    "review_count",
    "main_thumbnail",
    "category",
    "shop",
}


def home_data(response):
    return response.data["data"]


def slugs(products):
    return [product["slug"] for product in products]


class HomeCatalogTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.mains = [create_category(name=name) for name in ("Apparel", "Books", "Crafts", "Decor")]
        self.leaf = create_category(name="Silk", slug="apparel-silk", parent=self.mains[0])

    def stocked(self, sku, category, quantity=3, **overrides):
        return create_stocked_product(self.shop, category, sku=sku, quantity=quantity, **overrides)

    def test_returns_sections_in_one_public_request(self):
        products = [self.stocked(f"N-{index}", self.leaf) for index in range(10)]
        book = self.stocked("B-1", self.mains[1])

        response = self.client.get(HOME_URL)

        self.assertEqual(response.status_code, 200)
        data = home_data(response)
        names = [category["name"] for category in data["categories"]]
        self.assertEqual(names, ["Apparel", "Books", "Crafts", "Decor", "Sarees"])
        self.assertEqual(slugs(data["new_arrivals"]), slugs_newest_first([book, *products])[:8])
        shelves = {shelf["category"]["name"]: slugs(shelf["products"]) for shelf in data["category_shelves"]}
        self.assertEqual(shelves, {"Apparel": slugs_newest_first(products)[:4], "Books": [book.slug]})

    def test_products_are_lightweight_cards(self):
        product = self.stocked("C-1", self.leaf, discount_price=Decimal("800.00"))
        ProductImage.objects.create(
            product=product,
            image="https://cdn.example/full.webp",
            thumbnail="https://cdn.example/thumb.webp",
            is_primary=True,
        )
        ProductImage.objects.create(product=product, image="https://cdn.example/other.webp")
        ProductReview.objects.create(product=product, customer=self.customer, rating=4)

        card = home_data(self.client.get(HOME_URL))["new_arrivals"][0]

        self.assertEqual(set(card), CARD_FIELDS)
        self.assertEqual(card["main_thumbnail"], "https://cdn.example/thumb.webp")
        self.assertEqual(card["effective_price"], "800.00")
        self.assertIs(card["in_stock"], True)
        self.assertEqual(card["review_count"], 1)
        self.assertEqual(card["average_rating"], "4.0")
        self.assertEqual(card["category"]["path"][0]["name"], "Apparel")

    def test_thumbnail_falls_back_to_the_primary_image(self):
        product = self.stocked("C-2", self.leaf)
        ProductImage.objects.create(product=product, image="https://cdn.example/only.webp", is_primary=True)

        card = home_data(self.client.get(HOME_URL))["new_arrivals"][0]

        self.assertEqual(card["main_thumbnail"], "https://cdn.example/only.webp")

    def test_sold_out_product_is_not_in_stock(self):
        self.stocked("S-0", self.leaf, quantity=0)

        card = home_data(self.client.get(HOME_URL))["new_arrivals"][0]

        self.assertIs(card["in_stock"], False)

    def test_hidden_products_and_categories_are_excluded(self):
        visible = self.stocked("V-1", self.leaf)
        self.stocked("I-1", self.leaf, is_active=False)
        suspended = create_shop(create_seller(email="suspended@example.com"), Shop.ApprovalStatus.SUSPENDED)
        create_stocked_product(suspended, self.leaf, sku="SU-1", quantity=1)
        hidden_category = create_category(name="Archive", is_active=False)
        create_stocked_product(self.shop, hidden_category, sku="HC-1", quantity=1)

        data = home_data(self.client.get(HOME_URL))

        self.assertEqual(slugs(data["new_arrivals"]), [visible.slug])
        self.assertNotIn("Archive", [category["name"] for category in data["categories"]])

    def test_only_the_first_three_main_categories_get_shelves(self):
        self.stocked("D-1", self.mains[3])

        data = home_data(self.client.get(HOME_URL))

        self.assertEqual(data["category_shelves"], [])

    def test_invalid_token_does_not_block_the_public_home(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")

        self.assertEqual(self.client.get(HOME_URL).status_code, 200)

    def test_query_count_does_not_grow_with_products(self):
        for index in range(12):
            self.stocked(f"Q-{index}", self.leaf)

        with self.assertNumQueries(5):
            self.client.get(HOME_URL)


def slugs_newest_first(products):
    ordered = sorted(products, key=lambda product: (product.created_at, product.id), reverse=True)
    return [product.slug for product in ordered]


class CatalogListPayloadTests(ProductApiTestCase):

    def test_product_lists_return_cards_and_detail_stays_complete(self):
        product = create_stocked_product(self.shop, self.category, sku="P-1", quantity=2)

        card = self.client.get(PRODUCTS_URL).data["data"]["results"][0]
        detail = self.client.get(product_detail_url(product.slug)).data["data"]["product"]

        self.assertEqual(set(card), CARD_FIELDS)
        self.assertTrue({"description", "variants", "images", "has_options"} <= set(detail))

    def test_list_query_count_does_not_grow_with_products(self):
        for index in range(10):
            create_stocked_product(self.shop, self.category, sku=f"L-{index}", quantity=1)

        with self.assertNumQueries(2):
            self.client.get(PRODUCTS_URL)


class CatalogCacheTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_stocked_product(self.shop, self.category, sku="K-1", quantity=4, price=Decimal("900.00"))

    def first_card(self):
        return home_data(self.client.get(HOME_URL))["new_arrivals"][0]

    def test_repeated_requests_are_served_from_cache(self):
        self.client.get(HOME_URL)

        with self.assertNumQueries(0):
            self.assertEqual(self.client.get(HOME_URL).status_code, 200)

    def test_price_change_through_the_api_is_visible_immediately(self):
        self.assertEqual(self.first_card()["price"], "900.00")
        self.authenticate(self.seller)

        response = self.client.patch(my_product_url(self.product.id), {"price": "750.00"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.client.credentials()
        self.assertEqual(self.first_card()["price"], "750.00")
        self.assertEqual(self.client.get(PRODUCTS_URL).data["data"]["results"][0]["price"], "750.00")
        detail = self.client.get(product_detail_url(self.product.slug)).data["data"]["product"]
        self.assertEqual(detail["price"], "750.00")

    def test_inventory_change_invalidates_cache(self):
        self.assertIs(self.first_card()["in_stock"], True)
        inventory = Inventory.objects.get(product=self.product)

        InventoryRepository.compare_and_set_quantity(inventory.id, 4, 0)

        self.assertIs(self.first_card()["in_stock"], False)

    def test_shop_suspension_invalidates_cache(self):
        self.first_card()

        ShopRepository.update_status_if(
            self.shop.id,
            [Shop.ApprovalStatus.APPROVED],
            Shop.ApprovalStatus.SUSPENDED,
            suspension_reason="Policy review.",
            suspended_at=timezone.now(),
        )

        self.assertEqual(home_data(self.client.get(HOME_URL))["new_arrivals"], [])

    def test_product_save_and_new_reviews_invalidate_cache(self):
        self.first_card()
        Product.objects.filter(pk=self.product.pk).first().save()
        ProductReview.objects.create(product=self.product, customer=self.customer, rating=5)

        self.assertEqual(self.first_card()["review_count"], 1)

    def test_category_changes_invalidate_cached_categories(self):
        self.assertEqual(len(home_data(self.client.get(HOME_URL))["categories"]), 1)

        create_category(name="Pottery")

        self.assertEqual(len(home_data(self.client.get(HOME_URL))["categories"]), 2)

    def test_one_invalidation_is_scheduled_after_commit_per_transaction(self):
        self.first_card()
        ProductReview.objects.create(product=self.product, customer=self.customer, rating=5)
        ProductReview.objects.create(product=self.product, customer=self.seller, rating=3)

        callbacks = [entry[1] for entry in connection.run_on_commit]
        scheduled = [callback for callback in callbacks if getattr(callback, "__self__", None) is catalog_cache]
        self.assertEqual(len(scheduled), 1)
        version = caches[CATALOG_CACHE_ALIAS].get("catalog:version")
        scheduled[0]()
        self.assertNotEqual(caches[CATALOG_CACHE_ALIAS].get("catalog:version"), version)

    def test_cache_failure_falls_back_to_the_database(self):
        backend = caches[CATALOG_CACHE_ALIAS]
        with mock.patch.object(backend, "get_many", side_effect=ConnectionError("cache down")), \
                mock.patch.object(backend, "set", side_effect=ConnectionError("cache down")), \
                self.assertLogs("src.common.caching", level="WARNING"):
            response = self.client.get(HOME_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(home_data(response)["new_arrivals"][0]["slug"], self.product.slug)

    def test_disabled_section_is_never_cached(self):
        with self.settings(CATALOG_CACHE_SECONDS={"home": 0}):
            self.client.get(HOME_URL)
            with CaptureQueriesContext(connection) as queries:
                self.client.get(HOME_URL)

        self.assertGreater(len(queries), 0)


class UserChangeInvalidationTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_stocked_product(self.shop, self.category, sku="U-1", quantity=1)

    def test_deactivating_the_seller_hides_their_products(self):
        self.assertEqual(len(home_data(self.client.get(HOME_URL))["new_arrivals"]), 1)

        self.seller.is_active = False
        self.seller.save(update_fields=["is_active"])

        self.assertEqual(home_data(self.client.get(HOME_URL))["new_arrivals"], [])

    def test_login_timestamps_do_not_clear_the_catalogue(self):
        self.client.get(HOME_URL)
        self.seller.last_login = timezone.now()
        self.seller.save(update_fields=["last_login"])

        with self.assertNumQueries(0):
            self.client.get(HOME_URL)
