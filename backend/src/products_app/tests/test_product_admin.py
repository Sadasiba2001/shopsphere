from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from rest_framework import status

from src.products_app.models import Product
from src.products_app.tests.helpers import (
    ADMIN_PRODUCTS_URL,
    ProductApiTestCase,
    admin_product_url,
    create_category,
    create_product,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, create_shop


class AdminProductTests(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_product(self.shop, self.category, sku="S-1")
        self.inactive = create_product(self.other_shop, self.category, sku="O-1", is_active=False)

    def test_admin_lists_products_across_shops(self):
        self.authenticate(self.admin)

        response = self.client.get(ADMIN_PRODUCTS_URL)
        by_shop = self.client.get(ADMIN_PRODUCTS_URL, {"shop": self.other_shop.id})
        inactive = self.client.get(ADMIN_PRODUCTS_URL, {"is_active": "false"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["count"], 2)
        self.assertEqual([p["id"] for p in by_shop.data["data"]["results"]], [self.inactive.id])
        self.assertEqual([p["id"] for p in inactive.data["data"]["results"]], [self.inactive.id])

    def test_admin_views_any_product(self):
        self.authenticate(self.admin)

        response = self.client.get(admin_product_url(self.inactive.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["data"]["product"]["is_active"])
        self.assertEqual(self.client.get(admin_product_url(9999)).status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_deactivates_and_activates_product(self):
        self.authenticate(self.admin)

        deactivated = self.client.post(admin_product_url(self.product.id, "deactivate"))
        activated = self.client.post(admin_product_url(self.inactive.id, "activate"))

        self.assertFalse(deactivated.data["data"]["product"]["is_active"])
        self.assertTrue(activated.data["data"]["product"]["is_active"])

    def test_seller_and_customer_cannot_use_admin_endpoints(self):
        for user in (self.seller, self.customer):
            with self.subTest(user=user.email):
                self.authenticate(user)
                self.assertEqual(self.client.get(ADMIN_PRODUCTS_URL).status_code, status.HTTP_403_FORBIDDEN)
                response = self.client.post(admin_product_url(self.product.id, "deactivate"))
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.product.refresh_from_db()
        self.assertTrue(self.product.is_active)

    def test_admin_has_no_product_delete_endpoint(self):
        self.authenticate(self.admin)

        response = self.client.delete(admin_product_url(self.product.id))

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())


class ProductDatabaseConstraintTests(TestCase):

    def setUp(self):
        self.shop = create_shop(create_seller(), Shop.ApprovalStatus.APPROVED)
        self.category = create_category()

    def test_database_rejects_invalid_discount_and_duplicate_sku(self):
        create_product(self.shop, self.category, sku="S-1")
        invalid_rows = (
            {"sku": "S-1", "slug": "dup"},
            {"sku": "S-2", "slug": "s-2", "discount_price": 2000},
            {"sku": "S-3", "slug": "s-3", "price": 0},
        )
        for fields in invalid_rows:
            with self.subTest(fields=fields), self.assertRaises(IntegrityError), transaction.atomic():
                create_product(self.shop, self.category, **fields)

    def test_shop_with_products_cannot_be_deleted(self):
        create_product(self.shop, self.category)

        with self.assertRaises(ProtectedError):
            self.shop.delete()

    def test_deleting_a_category_unassigns_its_products(self):
        product = create_product(self.shop, self.category)

        self.category.delete()

        product.refresh_from_db()
        self.assertIsNone(product.category_id)
