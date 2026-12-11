from decimal import Decimal

from django.urls import reverse

from src.cart_app.tests.helpers import CART_URL, put_in_cart
from src.delivery_app.models import DeliveryPricing
from src.orders_app.models import Order
from src.orders_app.tests.helpers import ORDERS_URL, OrderApiTestCase, order_url

PRICING_URL = reverse("delivery:admin-pricing")
CHECKOUT_URL = reverse("cart:checkout-preview")


def set_pricing(charge, minimum=None):
    return DeliveryPricing.objects.create(
        charge=Decimal(charge),
        free_delivery_minimum=None if minimum is None else Decimal(minimum),
    )


class AdminDeliveryPricingTests(OrderApiTestCase):

    def save(self, body, user=None):
        self.authenticate(user or self.admin)
        return self.client.post(PRICING_URL, body, format="json")

    def test_admin_sets_pricing_and_changes_are_kept(self):
        self.save({"charge": "50.00"})
        response = self.save({"charge": "60.00", "free_delivery_minimum": "999.00"})

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["data"]["pricing"]["created_by"]["id"], self.admin.id)
        changes = self.client.get(PRICING_URL).data["data"]["results"]
        self.assertEqual([change["charge"] for change in changes], ["60.00", "50.00"])
        self.assertEqual(changes[0]["free_delivery_minimum"], "999.00")

    def test_invalid_amounts_are_rejected(self):
        for body in ({}, {"charge": "-1"}, {"charge": "10.001"}, {"charge": "10", "free_delivery_minimum": "0"}):
            with self.subTest(body=body):
                self.assertEqual(self.save(body).status_code, 400)
        self.assertFalse(DeliveryPricing.objects.exists())

    def test_only_admins_manage_pricing(self):
        for user in (self.customer, self.seller):
            with self.subTest(role=user.role):
                self.assertEqual(self.save({"charge": "0"}, user).status_code, 403)
                self.assertEqual(self.client.get(PRICING_URL).status_code, 403)


class DeliveryChargeTests(OrderApiTestCase):

    def cart(self):
        return self.client.get(CART_URL).data["data"]["cart"]

    def checkout(self):
        return self.client.post(CHECKOUT_URL, {"address_id": self.address.id}, format="json").data["data"]["checkout"]

    def place_order(self, **extra):
        return self.client.post(ORDERS_URL, {"address_id": self.address.id, **extra}, format="json")

    def test_delivery_is_free_until_pricing_is_configured(self):
        put_in_cart(self.customer, self.saree, 1)

        self.assertEqual(self.cart()["delivery_charge"], "0.00")
        self.assertEqual(self.cart()["total"], "1199.99")

    def test_charge_is_the_same_in_cart_checkout_and_order(self):
        set_pricing("50.00", "2000.00")
        put_in_cart(self.customer, self.saree, 1)

        cart, checkout = self.cart(), self.checkout()
        order = self.place_order().data["data"]["order"]

        self.assertEqual({cart["delivery_charge"], checkout["delivery_charge"], order["delivery_charge"]}, {"50.00"})
        self.assertEqual({cart["total"], checkout["total"], order["total_amount"]}, {"1249.99"})

    def test_discounted_total_decides_free_delivery(self):
        set_pricing("50.00", "1200.00")
        put_in_cart(self.customer, self.saree, 1)
        self.assertEqual(self.cart()["delivery_charge"], "50.00")

        set_pricing("50.00", "1199.99")
        self.assertEqual(self.cart()["delivery_charge"], "0.00")

    def test_empty_cart_has_no_charge(self):
        set_pricing("50.00")

        self.assertEqual(self.cart()["total"], "0.00")

    def test_order_keeps_its_charge_when_pricing_changes(self):
        set_pricing("50.00")
        order = self.place((self.saree, 1))

        set_pricing("80.00")

        self.assertEqual(self.client.get(order_url(order.id)).data["data"]["order"]["delivery_charge"], "50.00")

    def test_customer_cannot_submit_a_delivery_charge(self):
        set_pricing("50.00")
        put_in_cart(self.customer, self.saree, 1)

        self.assertEqual(self.place_order(delivery_charge="0.00").status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_changed_total_must_be_reviewed_before_ordering(self):
        put_in_cart(self.customer, self.saree, 1)
        seen_total = self.checkout()["total"]
        set_pricing("50.00")

        self.assertEqual(self.place_order(expected_total=seen_total).status_code, 409)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.place_order(expected_total="1249.99").status_code, 201)

    def test_partial_cancellation_keeps_the_charge_and_full_cancellation_removes_it(self):
        set_pricing("50.00")
        order = self.place((self.saree, 1), (self.dupatta, 1))
        item_url = reverse("customer-orders:item-cancel", args=[order.id, self.item_of(order, self.saree).id])

        partly_cancelled = self.client.post(item_url, {}, format="json").data["data"]["order"]
        cancelled = self.client.post(order_url(order.id, "cancel"), {}, format="json").data["data"]["order"]

        self.assertEqual(partly_cancelled["delivery_charge"], "50.00")
        self.assertEqual(partly_cancelled["total_amount"], "500.50")
        self.assertEqual(cancelled["total_amount"], "0.00")
