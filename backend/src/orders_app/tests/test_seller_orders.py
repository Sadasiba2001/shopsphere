from rest_framework import status

from src.orders_app.models import OrderStatus, OrderStatusHistory
from src.orders_app.tests.helpers import SELLER_ORDERS_URL, OrderApiTestCase, order_url, seller_order_url
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, set_status


class SellerOrderAccessTests(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.shared_order = self.place((self.saree, 2), (self.dupatta, 1))
        self.other_shop_order = self.place((self.dupatta, 1))
        self.authenticate(self.seller)

    def test_lists_only_orders_with_own_items(self):
        response = self.client.get(SELLER_ORDERS_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["data"]["results"]
        self.assertEqual([order["id"] for order in results], [self.shared_order.id])
        self.assertEqual([item["product_id"] for item in results[0]["items"]], [self.saree.id])

    def test_detail_hides_other_shops_items_and_totals(self):
        response = self.client.get(seller_order_url(self.shared_order.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order_data = response.data["data"]["order"]
        self.assertEqual([item["product_id"] for item in order_data["items"]], [self.saree.id])
        self.assertEqual(order_data["items_total"], "2399.98")
        self.assertEqual(order_data["delivery_address"]["full_name"], self.address.full_name)
        for private_field in ("total_amount", "subtotal", "shops", "history", "customer"):
            self.assertNotIn(private_field, order_data)

    def test_cannot_view_order_without_own_items(self):
        response = self.client.get(seller_order_url(self.other_shop_order.id))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_update_another_shops_items(self):
        response = self.client.post(seller_order_url(self.other_shop_order.id, "confirm"))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.item_of(self.other_shop_order, self.dupatta).status, OrderStatus.PENDING)

    def test_confirm_updates_only_own_items(self):
        response = self.client.post(seller_order_url(self.shared_order.id, "confirm"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["order"]["status"], OrderStatus.CONFIRMED)
        self.assertEqual(self.item_of(self.shared_order, self.saree).status, OrderStatus.CONFIRMED)
        self.assertEqual(self.item_of(self.shared_order, self.dupatta).status, OrderStatus.PENDING)

    def test_filters_by_own_item_status(self):
        self.client.post(seller_order_url(self.shared_order.id, "confirm"))

        confirmed = self.client.get(SELLER_ORDERS_URL, {"status": OrderStatus.CONFIRMED})
        pending = self.client.get(SELLER_ORDERS_URL, {"status": OrderStatus.PENDING})

        self.assertEqual(confirmed.data["data"]["count"], 1)
        self.assertEqual(pending.data["data"]["count"], 0)

    def test_seller_without_shop_gets_not_found(self):
        self.authenticate(create_seller(email="new.seller@example.com"))

        response = self.client.get(SELLER_ORDERS_URL)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_suspended_shop_can_view_but_not_update(self):
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)

        view = self.client.get(seller_order_url(self.shared_order.id))
        update = self.client.post(seller_order_url(self.shared_order.id, "confirm"))

        self.assertEqual(view.status_code, status.HTTP_200_OK)
        self.assertEqual(update.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.item_of(self.shared_order, self.saree).status, OrderStatus.PENDING)

    def test_admin_cannot_use_seller_api(self):
        self.authenticate(self.admin)

        response = self.client.get(SELLER_ORDERS_URL)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class SellerStatusTransitionTests(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 1), (self.dupatta, 1))

    def refreshed_status(self):
        self.order.refresh_from_db()
        return self.order.status

    def test_full_fulfilment_flow(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship", "deliver")
        self.assertEqual(self.refreshed_status(), OrderStatus.PENDING)

        self.advance(self.other_seller, self.order, "confirm", "process", "ship", "deliver")

        self.assertEqual(self.refreshed_status(), OrderStatus.DELIVERED)
        self.assertEqual(set(self.order.items.values_list("status", flat=True)), {OrderStatus.DELIVERED})

    def test_parent_status_follows_least_advanced_item(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship")
        self.advance(self.other_seller, self.order, "confirm")

        self.assertEqual(self.refreshed_status(), OrderStatus.CONFIRMED)

        self.advance(self.other_seller, self.order, "process", "ship")

        self.assertEqual(self.refreshed_status(), OrderStatus.SHIPPED)

    def test_skipping_a_step_is_rejected(self):
        response = self.seller_action(self.seller, self.order, "ship")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.item_of(self.order, self.saree).status, OrderStatus.PENDING)

    def test_delivered_items_cannot_move_back(self):
        self.advance(self.seller, self.order, "confirm", "process", "ship", "deliver")

        for action in ("confirm", "process", "ship", "deliver"):
            response = self.seller_action(self.seller, self.order, action)
            self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.item_of(self.order, self.saree).status, OrderStatus.DELIVERED)

    def test_cancelled_items_cannot_be_fulfilled(self):
        self.authenticate(self.customer)
        self.client.post(order_url(self.order.id, "cancel"), format="json")

        response = self.seller_action(self.seller, self.order, "confirm")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_transitions_are_recorded_in_history(self):
        self.advance(self.seller, self.order, "confirm")

        item_entry = OrderStatusHistory.objects.get(order_item=self.item_of(self.order, self.saree))
        self.assertEqual((item_entry.previous_status, item_entry.new_status), (OrderStatus.PENDING, OrderStatus.CONFIRMED))
        self.assertEqual(item_entry.changed_by, self.seller)
        self.assertFalse(
            OrderStatusHistory.objects.filter(order=self.order, order_item=None, new_status=OrderStatus.CONFIRMED).exists()
        )

        self.advance(self.other_seller, self.order, "confirm")

        order_entry = OrderStatusHistory.objects.get(order=self.order, order_item=None, new_status=OrderStatus.CONFIRMED)
        self.assertEqual(order_entry.previous_status, OrderStatus.PENDING)
        self.assertEqual(order_entry.changed_by, self.other_seller)
