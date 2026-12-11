from decimal import Decimal

from rest_framework import status

from src.products_app.tests.helpers import (
    MY_PRODUCTS_URL,
    ProductApiTestCase,
    create_category,
    create_product,
    my_product_url,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class SellerProductListTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.other_category = create_category(name="Kurtas")
        self.saree = create_product(self.shop, self.category, sku="S-1", name="Silk Saree")
        self.kurta = create_product(self.shop, self.other_category, sku="K-1", name="Linen Kurta", is_active=False)
        create_product(self.other_shop, self.category, sku="O-1", name="Other Saree")

    def list_ids(self, query=None):
        response = self.client.get(MY_PRODUCTS_URL, query or {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return [product["id"] for product in response.data["data"]["results"]]

    def test_seller_sees_only_own_products_including_inactive(self):
        self.authenticate(self.seller)

        self.assertCountEqual(self.list_ids(), [self.saree.id, self.kurta.id])

    def test_seller_filters_by_category_status_and_search(self):
        self.authenticate(self.seller)

        self.assertEqual(self.list_ids({"category": self.other_category.id}), [self.kurta.id])
        self.assertEqual(self.list_ids({"is_active": "false"}), [self.kurta.id])
        self.assertEqual(self.list_ids({"is_active": "true"}), [self.saree.id])
        self.assertEqual(self.list_ids({"search": "silk"}), [self.saree.id])
        self.assertEqual(self.list_ids({"search": "k-1"}), [self.kurta.id])

    def test_seller_list_is_paginated(self):
        self.authenticate(self.seller)

        response = self.client.get(MY_PRODUCTS_URL, {"page_size": 1})

        self.assertEqual(response.data["data"]["count"], 2)
        self.assertEqual(len(response.data["data"]["results"]), 1)
        self.assertIsNotNone(response.data["data"]["next"])

    def test_seller_with_suspended_shop_can_still_view_products(self):
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)
        self.authenticate(self.seller)

        self.assertCountEqual(self.list_ids(), [self.saree.id, self.kurta.id])

    def test_customer_and_admin_cannot_use_seller_list(self):
        for user in (self.customer, self.admin):
            with self.subTest(user=user.email):
                self.authenticate(user)
                self.assertEqual(self.client.get(MY_PRODUCTS_URL).status_code, status.HTTP_403_FORBIDDEN)


class SellerProductDetailTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_product(self.shop, self.category, sku="S-1", discount_price=Decimal("800.00"))
        self.other_product = create_product(self.other_shop, self.category, sku="O-1")

    def test_seller_views_own_product(self):
        self.authenticate(self.seller)

        response = self.client.get(my_product_url(self.product.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["product"]["id"], self.product.id)

    def test_seller_cannot_view_or_modify_another_sellers_product(self):
        self.authenticate(self.seller)
        requests = (
            ("get", my_product_url(self.other_product.id), None),
            ("patch", my_product_url(self.other_product.id), {"name": "Hijacked"}),
            ("post", my_product_url(self.other_product.id, "deactivate"), None),
            ("post", my_product_url(self.other_product.id, "activate"), None),
        )
        for method, url, payload in requests:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.other_product.refresh_from_db()
        self.assertEqual(self.other_product.name, "Product O-1")
        self.assertTrue(self.other_product.is_active)

    def test_seller_updates_own_product(self):
        self.authenticate(self.seller)

        response = self.client.patch(
            my_product_url(self.product.id),
            {"name": "Renamed Saree", "price": "900.00", "sku": "new-sku"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "Renamed Saree")
        self.assertEqual(self.product.sku, "NEW-SKU")
        self.assertEqual(self.product.slug, "product-s-1")

    def test_seller_cannot_change_ownership_or_slug(self):
        self.authenticate(self.seller)
        for payload in ({"shop": self.other_shop.id}, {"slug": "taken"}, {"is_active": False}):
            with self.subTest(payload=payload):
                response = self.client.patch(my_product_url(self.product.id), payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.product.refresh_from_db()
        self.assertEqual(self.product.shop, self.shop)
        self.assertTrue(self.product.is_active)

    def test_update_validates_price_against_existing_discount(self):
        self.authenticate(self.seller)

        response = self.client.patch(my_product_url(self.product.id), {"price": "700.00"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("discount_price", response.data["errors"])

    def test_update_can_clear_discount(self):
        self.authenticate(self.seller)

        response = self.client.patch(my_product_url(self.product.id), {"discount_price": None}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertIsNone(self.product.discount_price)

    def test_update_rejects_duplicate_sku_and_inactive_category(self):
        create_product(self.shop, self.category, sku="S-2")
        inactive_category = create_category(name="Archived", is_active=False)
        self.authenticate(self.seller)

        sku_response = self.client.patch(my_product_url(self.product.id), {"sku": "s-2"}, format="json")
        category_response = self.client.patch(
            my_product_url(self.product.id),
            {"category": inactive_category.id},
            format="json",
        )

        self.assertEqual(sku_response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(category_response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_update_is_rejected(self):
        self.authenticate(self.seller)

        response = self.client.patch(my_product_url(self.product.id), {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_seller_deactivates_and_activates_product(self):
        self.authenticate(self.seller)

        deactivated = self.client.post(my_product_url(self.product.id, "deactivate"))
        activated = self.client.post(my_product_url(self.product.id, "activate"))

        self.assertFalse(deactivated.data["data"]["product"]["is_active"])
        self.assertTrue(activated.data["data"]["product"]["is_active"])

    def test_seller_with_suspended_shop_cannot_modify_products(self):
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)
        self.authenticate(self.seller)

        patch_response = self.client.patch(my_product_url(self.product.id), {"name": "Nope"}, format="json")
        deactivate_response = self.client.post(my_product_url(self.product.id, "deactivate"))

        self.assertEqual(patch_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(deactivate_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthorized_users_cannot_modify_products(self):
        for user in (None, self.customer, self.admin):
            with self.subTest(user=getattr(user, "email", "anonymous")):
                self.client.credentials()
                if user is not None:
                    self.authenticate(user)
                response = self.client.patch(my_product_url(self.product.id), {"name": "Nope"}, format="json")
                expected = status.HTTP_401_UNAUTHORIZED if user is None else status.HTTP_403_FORBIDDEN
                self.assertEqual(response.status_code, expected)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "Product S-1")
