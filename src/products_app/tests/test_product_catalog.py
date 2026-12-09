from decimal import Decimal

from rest_framework import status

from src.products_app.tests.helpers import (
    PRODUCTS_URL,
    SEARCH_URL,
    ProductApiTestCase,
    category_products_url,
    create_category,
    create_product,
    product_detail_url,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, create_shop


class ProductVisibilityTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.visible = create_product(self.shop, self.category, sku="V-1")
        self.inactive = create_product(self.shop, self.category, sku="I-1", is_active=False)
        self.hidden_by_category = create_product(
            self.shop,
            create_category(name="Archived", is_active=False),
            sku="C-1",
        )
        self.hidden_by_shop = {}
        for approval_status in (
            Shop.ApprovalStatus.DRAFT,
            Shop.ApprovalStatus.PENDING,
            Shop.ApprovalStatus.REJECTED,
            Shop.ApprovalStatus.SUSPENDED,
        ):
            seller = create_seller(email=f"{approval_status.lower()}@example.com")
            shop = create_shop(seller, approval_status, name=f"{approval_status} Shop")
            self.hidden_by_shop[approval_status] = create_product(shop, self.category, sku=f"{approval_status}-1")

    def test_public_list_shows_only_visible_products(self):
        response = self.client.get(PRODUCTS_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [product["id"] for product in response.data["data"]["results"]]
        self.assertEqual(ids, [self.visible.id])
        self.assertNotIn("is_active", response.data["data"]["results"][0])

    def test_hidden_products_are_not_publicly_accessible(self):
        hidden_products = [self.inactive, self.hidden_by_category, *self.hidden_by_shop.values()]
        for product in hidden_products:
            with self.subTest(sku=product.sku):
                response = self.client.get(product_detail_url(product.slug))
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_visible_product_detail_is_public(self):
        response = self.client.get(product_detail_url(self.visible.slug))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["product"]["slug"], self.visible.slug)

    def test_authenticated_customer_sees_same_catalog(self):
        self.authenticate(self.customer)

        response = self.client.get(PRODUCTS_URL)

        self.assertEqual(response.data["data"]["count"], 1)

    def test_customer_cannot_create_through_public_collection(self):
        self.authenticate(self.customer)

        response = self.client.post(PRODUCTS_URL, {"name": "x"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ProductBrowsingTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.kurtas = create_category(name="Kurtas")
        self.cheap = create_product(
            self.shop,
            self.category,
            sku="A-1",
            name="Cotton Saree",
            brand="Asha",
            price=Decimal("500.00"),
        )
        self.discounted = create_product(
            self.shop,
            self.category,
            sku="B-1",
            name="Silk Saree",
            brand="Weave",
            price=Decimal("3000.00"),
            discount_price=Decimal("900.00"),
            description="Pure banarasi silk",
        )
        self.expensive = create_product(
            self.other_shop,
            self.kurtas,
            sku="C-1",
            name="Linen Kurta",
            brand="asha",
            price=Decimal("2000.00"),
        )

    def ids(self, url=PRODUCTS_URL, query=None):
        response = self.client.get(url, query or {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return [product["id"] for product in response.data["data"]["results"]]

    def test_default_ordering_is_newest_first(self):
        self.assertEqual(self.ids(), [self.expensive.id, self.discounted.id, self.cheap.id])

    def test_sorting(self):
        self.assertEqual(self.ids(query={"ordering": "price"}), [self.cheap.id, self.discounted.id, self.expensive.id])
        self.assertEqual(self.ids(query={"ordering": "-price"}), [self.expensive.id, self.discounted.id, self.cheap.id])
        self.assertEqual(self.ids(query={"ordering": "name"}), [self.cheap.id, self.expensive.id, self.discounted.id])
        self.assertEqual(self.ids(query={"ordering": "oldest"}), [self.cheap.id, self.discounted.id, self.expensive.id])

    def test_invalid_ordering_is_rejected(self):
        response = self.client.get(PRODUCTS_URL, {"ordering": "shop__owner__password"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filters_by_category_brand_and_effective_price(self):
        self.assertEqual(self.ids(query={"category": self.kurtas.id}), [self.expensive.id])
        self.assertCountEqual(self.ids(query={"brand": "ASHA"}), [self.cheap.id, self.expensive.id])
        self.assertCountEqual(
            self.ids(query={"min_price": "600", "max_price": "1000"}),
            [self.discounted.id],
        )

    def test_invalid_price_range_is_rejected(self):
        response = self.client.get(PRODUCTS_URL, {"min_price": "100", "max_price": "50"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("min_price", response.data["errors"])

    def test_search_matches_name_description_and_sku(self):
        self.assertCountEqual(self.ids(query={"search": "saree"}), [self.cheap.id, self.discounted.id])
        self.assertEqual(self.ids(query={"search": "banarasi"}), [self.discounted.id])
        self.assertEqual(self.ids(query={"search": "c-1"}), [self.expensive.id])

    def test_search_endpoint_requires_search_term(self):
        self.assertEqual(self.client.get(SEARCH_URL).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.ids(SEARCH_URL, {"search": "kurta"}), [self.expensive.id])

    def test_search_endpoint_hides_inactive_products(self):
        create_product(self.shop, self.category, sku="Z-1", name="Hidden Kurta", is_active=False)

        self.assertEqual(self.ids(SEARCH_URL, {"search": "kurta"}), [self.expensive.id])

    def test_pagination(self):
        first_page = self.client.get(PRODUCTS_URL, {"page_size": 2})
        second_page = self.client.get(PRODUCTS_URL, {"page_size": 2, "page": 2})

        self.assertEqual(first_page.data["data"]["count"], 3)
        self.assertEqual(len(first_page.data["data"]["results"]), 2)
        self.assertEqual(len(second_page.data["data"]["results"]), 1)
        self.assertIsNone(second_page.data["data"]["next"])
        self.assertEqual(self.client.get(PRODUCTS_URL, {"page": 9}).status_code, status.HTTP_404_NOT_FOUND)

    def test_category_products_endpoint(self):
        self.assertEqual(self.ids(category_products_url(self.kurtas.slug)), [self.expensive.id])
        self.assertEqual(
            self.ids(category_products_url(self.category.slug), {"ordering": "price"}),
            [self.cheap.id, self.discounted.id],
        )

    def test_inactive_or_unknown_category_products_endpoint_returns_404(self):
        inactive = create_category(name="Hidden", is_active=False)
        for slug in (inactive.slug, "missing"):
            with self.subTest(slug=slug):
                response = self.client.get(category_products_url(slug))
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
