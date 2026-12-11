from datetime import timedelta

from django.db.models import ProtectedError
from django.utils import timezone
from rest_framework import status

from src.inventory_app.models import Inventory, MovementType, StockMovement
from src.inventory_app.tests.helpers import (
    MY_INVENTORY_URL,
    InventoryApiTestCase,
    my_inventory_url,
    stock_of,
)


class StockOperationTests(InventoryApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)

    def post(self, action, payload):
        return self.client.post(my_inventory_url(self.product.id, action), payload, format="json")

    def test_seller_adds_stock(self):
        response = self.post("stock-in", {"quantity": 10, "reason": "Supplier delivery", "reference": "PO-7"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["inventory"]["available_quantity"], 30)
        movement = StockMovement.objects.get()
        self.assertEqual(movement.movement_type, MovementType.STOCK_IN)
        self.assertEqual((movement.previous_quantity, movement.new_quantity, movement.quantity), (20, 30, 10))
        self.assertEqual(movement.performed_by, self.seller)
        self.assertEqual((movement.reason, movement.reference), ("Supplier delivery", "PO-7"))
        self.assertEqual(response.data["data"]["movement"]["change"], 10)

    def test_seller_removes_stock(self):
        response = self.post("stock-out", {"quantity": 5, "reason": "Damaged in storage"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(stock_of(self.product), 15)
        movement = StockMovement.objects.get()
        self.assertEqual(movement.movement_type, MovementType.STOCK_OUT)
        self.assertEqual((movement.previous_quantity, movement.new_quantity), (20, 15))
        self.assertEqual(response.data["data"]["movement"]["change"], -5)

    def test_stock_cannot_become_negative(self):
        response = self.post("stock-out", {"quantity": 21, "reason": "Too many"})

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(stock_of(self.product), 20)
        self.assertFalse(StockMovement.objects.exists())

    def test_stock_out_requires_reason(self):
        for payload in ({"quantity": 1}, {"quantity": 1, "reason": ""}, {"quantity": 1, "reason": "   "}):
            with self.subTest(payload=payload):
                response = self.post("stock-out", payload)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("reason", response.data["errors"])

    def test_zero_negative_and_non_integer_quantities_are_rejected(self):
        for action in ("stock-in", "stock-out"):
            for quantity in (0, -3, "abc", 1.5, None):
                with self.subTest(action=action, quantity=quantity):
                    response = self.post(action, {"quantity": quantity, "reason": "Test"})
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("quantity", response.data["errors"])
        self.assertEqual(stock_of(self.product), 20)
        self.assertFalse(StockMovement.objects.exists())

    def test_seller_adjusts_stock_to_physical_count(self):
        response = self.post("adjust", {"new_quantity": 17, "reason": "Physical count"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(stock_of(self.product), 17)
        movement = StockMovement.objects.get()
        self.assertEqual(movement.movement_type, MovementType.ADJUSTMENT)
        self.assertEqual((movement.previous_quantity, movement.new_quantity, movement.quantity), (20, 17, 3))
        self.assertEqual(movement.reason, "Physical count")

    def test_adjustment_can_increase_or_zero_stock(self):
        self.post("adjust", {"new_quantity": 25, "reason": "Found extra"})
        self.post("adjust", {"new_quantity": 0, "reason": "Written off"})

        self.assertEqual(stock_of(self.product), 0)
        self.assertEqual(StockMovement.objects.count(), 2)

    def test_invalid_adjustments_are_rejected(self):
        cases = (
            ({"new_quantity": -1, "reason": "x"}, "new_quantity"),
            ({"new_quantity": 5}, "reason"),
            ({"new_quantity": 20, "reason": "No change"}, "new_quantity"),
        )
        for payload, field_name in cases:
            with self.subTest(payload=payload):
                response = self.post("adjust", payload)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field_name, response.data["errors"])
        self.assertFalse(StockMovement.objects.exists())

    def test_server_controlled_fields_are_rejected(self):
        for field_name in ("previous_quantity", "performed_by", "movement_type", "created_at"):
            with self.subTest(field=field_name):
                response = self.post("stock-in", {"quantity": 1, field_name: "x"})
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field_name, response.data["errors"])

    def test_seller_views_inventory_and_updates_threshold(self):
        detail = self.client.get(my_inventory_url(self.product.id))
        updated = self.client.patch(my_inventory_url(self.product.id), {"low_stock_threshold": 25}, format="json")
        invalid = self.client.patch(my_inventory_url(self.product.id), {"low_stock_threshold": -1}, format="json")
        overwrite = self.client.patch(my_inventory_url(self.product.id), {"available_quantity": 999}, format="json")

        self.assertEqual(detail.data["data"]["inventory"]["available_quantity"], 20)
        self.assertTrue(updated.data["data"]["inventory"]["is_low_stock"])
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(overwrite.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(stock_of(self.product), 20)

    def test_seller_lists_and_searches_own_inventory(self):
        response = self.client.get(MY_INVENTORY_URL, {"search": "s-1"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["product"]["id"] for item in response.data["data"]["results"]], [self.product.id])
        empty = self.client.get(MY_INVENTORY_URL, {"search": "o-1"})
        self.assertEqual(empty.data["data"]["count"], 0)


class StockMovementHistoryTests(InventoryApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)
        url = my_inventory_url
        self.client.post(url(self.product.id, "stock-in"), {"quantity": 5}, format="json")
        self.client.post(url(self.product.id, "stock-out"), {"quantity": 2, "reason": "Damaged"}, format="json")
        self.client.post(url(self.product.id, "adjust"), {"new_quantity": 21, "reason": "Count"}, format="json")

    def movements(self, query=None):
        response = self.client.get(my_inventory_url(self.product.id, "movements"), query or {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["data"]

    def test_history_is_newest_first_with_quantities(self):
        results = self.movements()["results"]

        self.assertEqual([m["movement_type"] for m in results], ["ADJUSTMENT", "STOCK_OUT", "STOCK_IN"])
        self.assertEqual([(m["previous_quantity"], m["new_quantity"]) for m in results], [(23, 21), (25, 23), (20, 25)])
        self.assertEqual(results[0]["performed_by_role"], "SELLER")
        self.assertNotIn("performed_by", results[0])

    def test_filter_by_type_and_date(self):
        today = timezone.localdate()

        self.assertEqual(self.movements({"movement_type": "STOCK_OUT"})["count"], 1)
        self.assertEqual(self.movements({"date_from": today, "date_to": today})["count"], 3)
        self.assertEqual(self.movements({"date_from": today + timedelta(days=1)})["count"], 0)

    def test_invalid_filters_are_rejected(self):
        url = my_inventory_url(self.product.id, "movements")

        self.assertEqual(self.client.get(url, {"movement_type": "THEFT"}).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.get(url, {"date_from": "2026-12-10", "date_to": "2026-12-01"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_pagination(self):
        data = self.movements({"page_size": 2})

        self.assertEqual(data["count"], 3)
        self.assertEqual(len(data["results"]), 2)
        self.assertIsNotNone(data["next"])

    def test_movements_cannot_be_edited_or_deleted_through_api(self):
        url = my_inventory_url(self.product.id, "movements")
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, {"quantity": 1}, format="json")
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(StockMovement.objects.count(), 3)

    def test_inventory_with_history_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            Inventory.objects.get(product=self.product).delete()

