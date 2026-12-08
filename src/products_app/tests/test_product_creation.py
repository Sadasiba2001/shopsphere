from rest_framework import status

from src.products_app.models import Product
from src.products_app.tests.helpers import (
    PRODUCTS_URL,
    ProductApiTestCase,
    create_category,
    create_product,
    product_payload,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, create_shop, set_status


class ProductCreationTests(ProductApiTestCase):

    def test_approved_seller_creates_product_for_own_shop(self):
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        product_data = response.data["data"]["product"]
        self.assertEqual(product_data["slug"], "cotton-saree")
        self.assertEqual(product_data["sku"], "CS-001")
        self.assertEqual(product_data["effective_price"], "1200.00")
        self.assertTrue(product_data["is_active"])
        self.assertIsNone(product_data["main_image"])
        self.assertEqual(product_data["shop"]["id"], self.shop.id)
        self.assertEqual(Product.objects.get().shop, self.shop)

    def test_shop_in_payload_is_rejected(self):
        self.authenticate(self.seller)

        response = self.client.post(
            PRODUCTS_URL,
            product_payload(self.category, shop=self.other_shop.id),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("shop", response.data["errors"])
        self.assertFalse(Product.objects.exists())

    def test_protected_fields_are_rejected(self):
        self.authenticate(self.seller)
        for field_name, value in (("slug", "custom"), ("is_active", False), ("id", 99), ("owner", 1)):
            with self.subTest(field=field_name):
                response = self.client.post(
                    PRODUCTS_URL,
                    product_payload(self.category, **{field_name: value}),
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field_name, response.data["errors"])

    def test_customer_cannot_create_product(self):
        self.authenticate(self.customer)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_cannot_create_product(self):
        self.authenticate(self.admin)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_user_cannot_create_product(self):
        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_seller_without_sellable_shop_cannot_create_product(self):
        self.authenticate(self.seller)
        for approval_status in (
            Shop.ApprovalStatus.DRAFT,
            Shop.ApprovalStatus.PENDING,
            Shop.ApprovalStatus.REJECTED,
            Shop.ApprovalStatus.SUSPENDED,
        ):
            with self.subTest(status=approval_status):
                set_status(self.shop, approval_status)
                response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Product.objects.exists())

    def test_seller_without_shop_cannot_create_product(self):
        shopless_seller = create_seller(email="shopless@example.com")
        self.authenticate(shopless_seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_sku_in_same_shop_is_rejected(self):
        create_product(self.shop, self.category, sku="CS-001")
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("sku", response.data["errors"])

    def test_same_sku_is_allowed_in_another_shop(self):
        create_product(self.other_shop, self.category, sku="CS-001")
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_duplicate_names_get_unique_slugs(self):
        create_product(self.other_shop, self.category, sku="X-1", name="Cotton Saree", slug="cotton-saree")
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.data["data"]["product"]["slug"], "cotton-saree-2")

    def test_reserved_route_names_are_not_used_as_slugs(self):
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category, name="My"), format="json")

        self.assertEqual(response.data["data"]["product"]["slug"], "my-2")

    def test_invalid_prices_are_rejected(self):
        self.authenticate(self.seller)
        cases = (
            ({"price": "0"}, "price"),
            ({"price": "-5"}, "price"),
            ({"price": "abc"}, "price"),
            ({"discount_price": "1500.00"}, "discount_price"),
            ({"discount_price": "2000.00"}, "discount_price"),
            ({"discount_price": "0"}, "discount_price"),
        )
        for overrides, field_name in cases:
            with self.subTest(overrides=overrides):
                response = self.client.post(PRODUCTS_URL, product_payload(self.category, **overrides), format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field_name, response.data["errors"])
        self.assertFalse(Product.objects.exists())

    def test_discount_price_is_optional(self):
        self.authenticate(self.seller)
        payload = product_payload(self.category)
        payload.pop("discount_price")

        response = self.client.post(PRODUCTS_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["product"]["effective_price"], "1500.00")

    def test_invalid_category_references_are_rejected(self):
        inactive_category = create_category(name="Archived", is_active=False)
        self.authenticate(self.seller)
        for category_id in (inactive_category.id, 9999):
            with self.subTest(category=category_id):
                response = self.client.post(
                    PRODUCTS_URL,
                    {**product_payload(self.category), "category": category_id},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("category", response.data["errors"])

    def test_invalid_sku_format_is_rejected(self):
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category, sku="bad sku!"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sku", response.data["errors"])

    def test_required_fields_are_enforced(self):
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field_name in ("category", "name", "sku", "price"):
            self.assertIn(field_name, response.data["errors"])

    def test_suspended_other_shop_does_not_block_approved_seller(self):
        suspended_seller = create_seller(email="suspended@example.com")
        create_shop(suspended_seller, Shop.ApprovalStatus.SUSPENDED, name="Suspended Shop")
        self.authenticate(self.seller)

        response = self.client.post(PRODUCTS_URL, product_payload(self.category), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
