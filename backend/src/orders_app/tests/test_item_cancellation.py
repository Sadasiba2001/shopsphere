from decimal import Decimal

from django.urls import reverse

from src.inventory_app.models import Inventory
from src.orders_app.models import OrderStatus
from src.orders_app.tests.helpers import OrderApiTestCase, order_url, seller_order_url


class ItemCancellationTestCase(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 2), (self.dupatta, 1))
        self.saree_item = self.item_of(self.order, self.saree)
        self.dupatta_item = self.item_of(self.order, self.dupatta)

    def stock_of(self, product):
        return Inventory.objects.get(product=product).available_quantity

    def status_of(self, item):
        item.refresh_from_db()
        return item.status


class CustomerItemCancellationTests(ItemCancellationTestCase):

    def cancel_item(self, item_id, customer=None, reason="Changed my mind"):
        self.authenticate(customer or self.customer)
        url = reverse("customer-orders:item-cancel", args=[self.order.id, item_id])
        return self.client.post(url, {"reason": reason}, format="json")

    def test_cancels_one_item_and_recalculates_totals(self):
        stock_before = self.stock_of(self.saree)

        response = self.cancel_item(self.saree_item.id)

        self.assertEqual(response.status_code, 200, response.data)
        order = response.data["data"]["order"]
        self.assertEqual(Decimal(order["total_amount"]), self.dupatta_item.item_total)
        self.assertEqual(order["status"], OrderStatus.PENDING)
        self.assertEqual(self.status_of(self.saree_item), OrderStatus.CANCELLED)
        self.assertEqual(self.status_of(self.dupatta_item), OrderStatus.PENDING)
        self.assertEqual(self.stock_of(self.saree), stock_before + 2)

    def test_repeated_cancellation_restores_stock_once(self):
        stock_before = self.stock_of(self.saree)
        self.cancel_item(self.saree_item.id)

        response = self.cancel_item(self.saree_item.id)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.stock_of(self.saree), stock_before + 2)

    def test_cancelling_the_last_item_cancels_the_order(self):
        self.cancel_item(self.saree_item.id)

        response = self.cancel_item(self.dupatta_item.id)

        self.assertEqual(response.data["data"]["order"]["status"], OrderStatus.CANCELLED)
        self.assertEqual(response.data["data"]["order"]["total_amount"], "0.00")

    def test_shipped_item_cannot_be_cancelled(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship")

        response = self.cancel_item(self.saree_item.id)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.status_of(self.saree_item), OrderStatus.SHIPPED)

    def test_items_of_other_orders_and_customers_are_not_found(self):
        other_order = self.place((self.saree, 1))

        self.assertEqual(self.cancel_item(self.item_of(other_order, self.saree).id).status_code, 404)
        self.assertEqual(self.cancel_item(self.saree_item.id, self.other_customer).status_code, 404)
        self.assertEqual(self.status_of(self.saree_item), OrderStatus.PENDING)

    def test_items_report_whether_they_can_be_cancelled(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship")
        self.authenticate(self.customer)

        order = self.client.get(order_url(self.order.id)).data["data"]["order"]

        flags = {item["id"]: item["can_cancel"] for shop in order["shops"] for item in shop["items"]}
        self.assertEqual(flags, {self.saree_item.id: False, self.dupatta_item.id: True})


class SellerItemCancellationTests(ItemCancellationTestCase):

    def cancel(self, body, seller=None):
        self.authenticate(seller or self.seller)
        return self.client.post(seller_order_url(self.order.id, "cancel"), body, format="json")

    def test_cancels_only_own_items_with_a_reason(self):
        stock_before = self.stock_of(self.saree)

        response = self.cancel({"reason": "Out of stock"})

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.status_of(self.saree_item), OrderStatus.CANCELLED)
        self.assertEqual(self.status_of(self.dupatta_item), OrderStatus.PENDING)
        self.assertEqual(self.stock_of(self.saree), stock_before + 2)
        history = response.data["data"]["order"]["item_history"]
        self.assertEqual(history[-1]["reason"], "Out of stock")
        self.assertEqual(history[-1]["changed_by_role"], "SELLER")
        self.assertEqual({entry["order_item_id"] for entry in history}, {self.saree_item.id})

    def test_reason_is_required(self):
        for body in ({}, {"reason": "   "}):
            with self.subTest(body=body):
                response = self.cancel(body)

                self.assertEqual(response.status_code, 400)
                self.assertIn("reason", response.data["errors"])
        self.assertEqual(self.status_of(self.saree_item), OrderStatus.PENDING)

    def test_cannot_select_another_shops_item(self):
        response = self.cancel({"reason": "Out of stock", "item_ids": [self.saree_item.id, self.dupatta_item.id]})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.status_of(self.saree_item), OrderStatus.PENDING)

    def test_delivered_items_cannot_be_cancelled(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship", "deliver")

        self.assertEqual(self.cancel({"reason": "Mistake"}).status_code, 409)
        selected = self.cancel({"reason": "Mistake", "item_ids": [self.saree_item.id]})
        self.assertEqual(selected.status_code, 409)

    def test_customer_cannot_use_the_seller_endpoint(self):
        self.assertEqual(self.cancel({"reason": "No"}, self.customer).status_code, 403)
