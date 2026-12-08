import importlib
from unittest import mock

from django.apps import apps
from django.db import IntegrityError, transaction
from rest_framework import status

from src.inventory_app.models import Inventory, MovementType, StockMovement
from src.inventory_app.services.inventory_initializer import InventoryInitializer
from src.products_app.models import Product
from src.products_app.services.product_service import ProductService
from src.products_app.tests.helpers import (
    PRODUCTS_URL,
    ProductApiTestCase,
    create_product,
    my_product_url,
    product_payload,
)

backfill_migration = importlib.import_module(
    "src.inventory_app.migrations.0002_backfill_inventory_for_existing_products"
)


class InventoryInitializationTests(ProductApiTestCase):

    def create(self, **overrides):
        self.authenticate(self.seller)
        return self.client.post(PRODUCTS_URL, product_payload(self.category, **overrides), format="json")

    def test_product_creation_creates_empty_inventory(self):
        response = self.create()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        product = Product.objects.get()
        self.assertEqual(product.inventory.available_quantity, 0)
        self.assertFalse(StockMovement.objects.exists())
        self.assertFalse(response.data["data"]["product"]["in_stock"])
        self.assertEqual(response.data["data"]["product"]["available_quantity"], 0)

    def test_initial_quantity_is_recorded_as_stock_in(self):
        response = self.create(initial_quantity=15)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["product"]["available_quantity"], 15)
        movement = StockMovement.objects.get()
        self.assertEqual(movement.movement_type, MovementType.STOCK_IN)
        self.assertEqual((movement.previous_quantity, movement.new_quantity, movement.quantity), (0, 15, 15))
        self.assertEqual(movement.performed_by, self.seller)
        self.assertEqual(movement.reason, "Initial stock")

    def test_invalid_initial_quantity_is_rejected(self):
        for value in (-1, "abc", 1.5, 10_000_001):
            with self.subTest(value=value):
                response = self.create(initial_quantity=value)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("initial_quantity", response.data["errors"])
        self.assertFalse(Product.objects.exists())
        self.assertFalse(Inventory.objects.exists())

    def test_initial_quantity_cannot_be_set_on_update(self):
        self.create()
        product = Product.objects.get()

        response = self.client.patch(my_product_url(product.id), {"initial_quantity": 50}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Inventory.objects.get().available_quantity, 0)

    def test_duplicate_inventory_records_are_prevented(self):
        self.create()
        product = Product.objects.get()

        with self.assertRaises(IntegrityError), transaction.atomic():
            Inventory.objects.create(product=product)

        self.assertEqual(Inventory.objects.count(), 1)

    def test_failed_inventory_creation_rolls_back_product(self):
        with mock.patch.object(InventoryInitializer, "initialize", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                ProductService().create_product(
                    self.seller,
                    {"category": self.category.id, "name": "Saree", "sku": "X-1", "price": 100},
                )

        self.assertFalse(Product.objects.exists())

    def test_backfill_creates_missing_inventory_only(self):
        legacy_product = create_product(self.shop, self.category, sku="L-1")
        stocked_product = create_product(self.shop, self.category, sku="L-2")
        Inventory.objects.create(product=stocked_product, available_quantity=4)

        backfill_migration.create_missing_inventories(apps, None)

        self.assertEqual(Inventory.objects.get(product=legacy_product).available_quantity, 0)
        self.assertEqual(Inventory.objects.get(product=stocked_product).available_quantity, 4)
