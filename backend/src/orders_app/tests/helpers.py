from django.urls import reverse

from src.cart_app.tests.helpers import CartApiTestCase, put_in_cart
from src.customers_app.tests.helpers import create_address
from src.orders_app.models import Order
from src.orders_app.services.order_placement_service import OrderPlacementService

ORDERS_URL = reverse("customer-orders:collection")
SELLER_ORDERS_URL = reverse("orders:seller-list")
ADMIN_ORDERS_URL = reverse("orders:admin-list")


def order_url(order_id, action=None):
    name = "customer-orders:detail" if action is None else f"customer-orders:{action}"
    return reverse(name, args=[order_id])


def seller_order_url(order_id, action=None):
    name = "orders:seller-detail" if action is None else f"orders:seller-{action}"
    return reverse(name, args=[order_id])


def admin_order_url(order_id):
    return reverse("orders:admin-detail", args=[order_id])


def place_order(customer, address, lines):
    for product, quantity in lines:
        put_in_cart(customer, product, quantity)
    order = OrderPlacementService().place_order(customer, address.id)
    return Order.objects.get(pk=order.id)


class OrderApiTestCase(CartApiTestCase):

    def setUp(self):
        super().setUp()
        self.address = create_address(self.customer, is_default=True)
        self.other_address = create_address(self.other_customer, is_default=True, full_name="Other Customer")

    def place(self, *lines, customer=None, address=None):
        return place_order(customer or self.customer, address or self.address, lines)

    def item_of(self, order, product):
        return order.items.get(product=product)

    def seller_action(self, seller, order, action):
        self.authenticate(seller)
        return self.client.post(seller_order_url(order.id, action))

    def advance(self, seller, order, *actions):
        for action in actions:
            response = self.seller_action(seller, order, action)
            self.assertEqual(response.status_code, 200, response.data)
