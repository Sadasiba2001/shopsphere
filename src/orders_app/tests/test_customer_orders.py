from decimal import Decimal

from rest_framework import status

from src.inventory_app.models import StockMovement
from src.inventory_app.tests.helpers import stock_of
from src.orders_app.models import OrderStatus, OrderStatusHistory
from src.orders_app.tests.helpers import ORDERS_URL, SELLER_ORDERS_URL, OrderApiTestCase, order_url


class CustomerOrderAccessTests(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 1))
        self.other_order = self.place((self.dupatta, 1), customer=self.other_customer, address=self.other_address)
        self.authenticate(self.customer)

    def test_lists_only_own_orders(self):
        response = self.client.get(ORDERS_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["count"], 1)
        self.assertEqual(response.data["data"]["results"][0]["order_number"], self.order.order_number)

    def test_filters_by_status(self):
        cancelled = self.place((self.dupatta, 1))
        self.client.post(order_url(cancelled.id, "cancel"), format="json")

        response = self.client.get(ORDERS_URL, {"status": OrderStatus.CANCELLED})

        self.assertEqual([order["id"] for order in response.data["data"]["results"]], [cancelled.id])

    def test_rejects_unknown_status_filter(self):
        response = self.client.get(ORDERS_URL, {"status": "LOST"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_views_own_order_details(self):
        response = self.client.get(order_url(self.order.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order_data = response.data["data"]["order"]
        self.assertEqual(order_data["order_number"], self.order.order_number)
        item = order_data["shops"][0]["items"][0]
        self.assertEqual(item["product_name"], self.saree.name)
        self.assertEqual(item["shop"], {"id": self.shop.id, "name": self.shop.name})
        self.assertNotIn("customer", order_data)

    def test_cannot_access_another_customers_order(self):
        for url in (order_url(self.other_order.id), order_url(self.other_order.id, "tracking")):
            self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        response = self.client.post(order_url(self.other_order.id, "cancel"), format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(stock_of(self.dupatta), 2)

    def test_customer_cannot_use_seller_order_api(self):
        response = self.client.get(SELLER_ORDERS_URL)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_seller_cannot_use_customer_order_api(self):
        self.authenticate(self.seller)

        response = self.client.get(order_url(self.order.id))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class CustomerCancellationTests(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 2), (self.dupatta, 1))
        self.authenticate(self.customer)

    def cancel(self, **data):
        return self.client.post(order_url(self.order.id, "cancel"), data, format="json")

    def restorations(self):
        return StockMovement.objects.filter(movement_type=StockMovement.Type.ORDER_RESTORATION)

    def test_cancelling_order_restores_stock(self):
        response = self.cancel(reason="Ordered by mistake.")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order_data = response.data["data"]["order"]
        self.assertEqual(order_data["status"], OrderStatus.CANCELLED)
        self.assertEqual(order_data["total_amount"], "0.00")
        self.assertEqual(stock_of(self.saree), 10)
        self.assertEqual(stock_of(self.dupatta), 3)
        self.assertEqual(self.restorations().count(), 2)
        self.assertEqual(set(self.order.items.values_list("status", flat=True)), {OrderStatus.CANCELLED})

    def test_cancellation_is_recorded_in_history(self):
        self.cancel(reason="Ordered by mistake.")

        order_entry = OrderStatusHistory.objects.get(order=self.order, order_item=None, new_status=OrderStatus.CANCELLED)
        self.assertEqual(order_entry.previous_status, OrderStatus.PENDING)
        self.assertEqual(order_entry.changed_by, self.customer)
        self.assertEqual(order_entry.reason, "Ordered by mistake.")
        item_entries = OrderStatusHistory.objects.filter(order=self.order, order_item__isnull=False)
        self.assertEqual(item_entries.count(), 2)

    def test_duplicate_cancellation_does_not_restore_twice(self):
        self.cancel()

        response = self.cancel()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(stock_of(self.saree), 10)
        self.assertEqual(stock_of(self.dupatta), 3)
        self.assertEqual(self.restorations().count(), 2)

    def test_partial_cancellation_keeps_shipped_items(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship")
        self.authenticate(self.customer)

        response = self.cancel()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order_data = response.data["data"]["order"]
        self.assertEqual(order_data["status"], OrderStatus.SHIPPED)
        self.assertEqual(order_data["subtotal"], "3000.00")
        self.assertEqual(order_data["discount_amount"], "600.02")
        self.assertEqual(order_data["total_amount"], "2399.98")
        self.assertEqual(order_data["item_count"], 2)
        self.assertEqual(self.item_of(self.order, self.saree).status, OrderStatus.SHIPPED)
        self.assertEqual(self.item_of(self.order, self.dupatta).status, OrderStatus.CANCELLED)
        self.assertEqual(stock_of(self.saree), 8)
        self.assertEqual(stock_of(self.dupatta), 3)

    def test_cannot_cancel_when_everything_is_shipped_or_delivered(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship", "deliver")
        self.advance(self.other_seller, self.order, "confirm", "process", "ship")
        self.authenticate(self.customer)

        response = self.cancel()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(self.restorations().exists())
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.SHIPPED)
        self.assertEqual(self.order.total_amount, Decimal("2850.48"))

    def test_processing_items_can_still_be_cancelled(self):
        self.advance(self.seller, self.order, "confirm", "process")
        self.authenticate(self.customer)

        response = self.cancel()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["order"]["status"], OrderStatus.CANCELLED)

    def test_rejects_unknown_fields(self):
        response = self.cancel(status=OrderStatus.DELIVERED)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CustomerTrackingTests(OrderApiTestCase):

    def test_tracking_shows_item_statuses_and_history(self):
        order = self.place((self.saree, 1), (self.dupatta, 1))
        self.advance(self.seller, order, "confirm")
        self.authenticate(self.customer)

        response = self.client.get(order_url(order.id, "tracking"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        tracking = response.data["data"]["tracking"]
        self.assertEqual(tracking["status"], OrderStatus.PENDING)
        statuses = {item["product_id"]: item["status"] for item in tracking["items"]}
        self.assertEqual(statuses, {self.saree.id: OrderStatus.CONFIRMED, self.dupatta.id: OrderStatus.PENDING})
        self.assertEqual(
            [(entry["previous_status"], entry["new_status"]) for entry in tracking["history"]],
            [("", OrderStatus.PENDING), (OrderStatus.PENDING, OrderStatus.CONFIRMED)],
        )
        self.assertEqual(tracking["history"][1]["product_name"], self.saree.name)
        self.assertNotIn("changed_by", tracking["history"][0])
