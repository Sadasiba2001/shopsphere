from decimal import Decimal

from django.urls import reverse

from src.inventory_app.tests.helpers import create_stocked_product
from src.products_app.tests.helpers import PRODUCTS_URL, SEARCH_URL, ProductApiTestCase, product_detail_url
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, create_shop, set_status


def shop_products_url(slug):
    return reverse("shop_products:list", args=[slug])


def slugs_of(response):
    return [product["slug"] for product in response.data["data"]["results"]]


class CustomerCatalogueTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.kurta = create_stocked_product(
            self.shop, self.category, sku="K-1", quantity=4, name="Kurta", brand="Fabindia", price=Decimal("900.00")
        )
        self.shawl = create_stocked_product(
            self.shop, self.category, sku="S-1", quantity=0, name="Shawl", brand="Pashmina", price=Decimal("300.00")
        )
        self.hidden = create_stocked_product(self.shop, self.category, sku="H-1", quantity=5, is_active=False)
        self.other = create_stocked_product(self.other_shop, self.category, sku="O-1", quantity=2, name="Other")

    def test_search_matches_brand(self):
        response = self.client.get(SEARCH_URL, {"search": "fabind"})

        self.assertEqual(slugs_of(response), [self.kurta.slug])

    def test_lists_products_of_an_approved_shop_only(self):
        response = self.client.get(shop_products_url(self.shop.slug))

        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(slugs_of(response), [self.kurta.slug, self.shawl.slug])

    def test_shop_products_support_filters_and_sorting(self):
        response = self.client.get(shop_products_url(self.shop.slug), {"ordering": "price", "max_price": "1000"})

        self.assertEqual(slugs_of(response), [self.shawl.slug, self.kurta.slug])

    def test_unapproved_or_unknown_shop_products_are_not_found(self):
        suspended = create_shop(create_seller(email="suspended@example.com"), Shop.ApprovalStatus.SUSPENDED)
        create_stocked_product(suspended, self.category, sku="X-1", quantity=1)
        pending = create_shop(create_seller(email="pending@example.com"), Shop.ApprovalStatus.PENDING)

        for slug in (suspended.slug, pending.slug, "no-such-shop"):
            self.assertEqual(self.client.get(shop_products_url(slug)).status_code, 404, slug)

    def test_suspending_a_shop_hides_its_products_everywhere(self):
        set_status(self.other_shop, Shop.ApprovalStatus.SUSPENDED)

        self.assertNotIn(self.other.slug, slugs_of(self.client.get(PRODUCTS_URL)))
        self.assertEqual(self.client.get(product_detail_url(self.other.slug)).status_code, 404)

    def test_inactive_product_is_hidden(self):
        self.assertEqual(self.client.get(product_detail_url(self.hidden.slug)).status_code, 404)
        self.assertNotIn(self.hidden.slug, slugs_of(self.client.get(PRODUCTS_URL)))

    def test_out_of_stock_products_show_as_out_of_stock_without_quantities(self):
        product = self.client.get(product_detail_url(self.shawl.slug)).data["data"]["product"]

        self.assertFalse(product["in_stock"])
        self.assertNotIn("available_quantity", product)
        self.assertNotIn("is_active", product)
        self.assertNotIn(self.shawl.slug, slugs_of(self.client.get(PRODUCTS_URL, {"in_stock": "true"})))

    def test_customer_sees_same_catalogue_as_guest(self):
        guest = slugs_of(self.client.get(PRODUCTS_URL, {"ordering": "name"}))
        self.authenticate(self.customer)

        self.assertEqual(slugs_of(self.client.get(PRODUCTS_URL, {"ordering": "name"})), guest)
