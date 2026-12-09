from django.test import SimpleTestCase
from rest_framework import status

from src.orders_app.models import OrderStatus
from src.orders_app.services.order_status_policy import derive_order_status
from src.orders_app.tests.helpers import ADMIN_ORDERS_URL, OrderApiTestCase, admin_order_url, order_url


class AdminOrderTests(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 1), (self.dupatta, 1))
        self.other_order = self.place((self.dupatta, 1), customer=self.other_customer, address=self.other_address)
        self.authenticate(self.customer)
        self.client.post(order_url(self.order.id, "cancel"), {"reason": "Changed my mind."}, format="json")
        self.authenticate(self.admin)

    def order_ids(self, **params):
        response = self.client.get(ADMIN_ORDERS_URL, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {order["id"] for order in response.data["data"]["results"]}

    def test_lists_all_orders(self):
        self.assertEqual(self.order_ids(), {self.order.id, self.other_order.id})

    def test_filters_by_status(self):
        self.assertEqual(self.order_ids(status=OrderStatus.CANCELLED), {self.order.id})

    def test_searches_by_order_number(self):
        self.assertEqual(self.order_ids(search=self.other_order.order_number), {self.other_order.id})

    def test_filters_by_customer(self):
        self.assertEqual(self.order_ids(customer=self.other_customer.id), {self.other_order.id})

    def test_filters_by_shop(self):
        self.assertEqual(self.order_ids(shop=self.shop.id), {self.order.id})
        self.assertEqual(self.order_ids(shop=self.other_shop.id), {self.order.id, self.other_order.id})

    def test_detail_includes_customer_items_and_history(self):
        response = self.client.get(admin_order_url(self.order.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order_data = response.data["data"]["order"]
        self.assertEqual(order_data["customer"]["email"], self.customer.email)
        self.assertEqual(sum(len(group["items"]) for group in order_data["shops"]), 2)
        cancellation = order_data["history"][-1]
        self.assertEqual(cancellation["new_status"], OrderStatus.CANCELLED)
        self.assertEqual(cancellation["reason"], "Changed my mind.")
        self.assertEqual(cancellation["changed_by"]["id"], self.customer.id)

    def test_unknown_order_returns_not_found(self):
        response = self.client.get(admin_order_url(999999))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_non_admins_are_forbidden(self):
        for user in (self.customer, self.seller):
            self.authenticate(user)
            self.assertEqual(self.client.get(ADMIN_ORDERS_URL).status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.get(admin_order_url(self.order.id)).status_code, status.HTTP_403_FORBIDDEN)


class DeriveOrderStatusTests(SimpleTestCase):

    def test_uses_least_advanced_active_item(self):
        statuses = [OrderStatus.DELIVERED, OrderStatus.PROCESSING, OrderStatus.CANCELLED]

        self.assertEqual(derive_order_status(statuses), OrderStatus.PROCESSING)

    def test_all_cancelled_items_cancel_the_order(self):
        self.assertEqual(derive_order_status([OrderStatus.CANCELLED] * 2), OrderStatus.CANCELLED)
