from smtplib import SMTPException
from unittest import mock

from django.core import mail
from django.urls import reverse

from src.cart_app.tests.helpers import put_in_cart
from src.orders_app.models import Order, OrderStatus
from src.orders_app.tests.helpers import ORDERS_URL, OrderApiTestCase, seller_order_url

DJANGO_SEND = "src.notifications_app.services.email_senders.EmailMultiAlternatives.send"


class OrderEmailTests(OrderApiTestCase):

    def post(self, url, body=None, user=None):
        self.authenticate(user or self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, body or {}, format="json")

    def place_by_api(self):
        put_in_cart(self.customer, self.saree, 1)
        put_in_cart(self.customer, self.dupatta, 1)
        return self.post(ORDERS_URL, {"address_id": self.address.id})

    def emails_to(self, user):
        return [message for message in mail.outbox if message.to == [user.email]]

    def test_order_placement_emails_customer_and_each_seller_about_own_items(self):
        self.assertEqual(self.place_by_api().status_code, 201)

        self.assertEqual(len(mail.outbox), 3)
        order = Order.objects.get()
        self.assertIn(order.order_number, self.emails_to(self.customer)[0].subject)
        self.assertIn(str(order.total_amount), self.emails_to(self.customer)[0].body)
        seller_email = self.emails_to(self.seller)[0]
        self.assertIn(self.saree.name, seller_email.body)
        self.assertNotIn(self.dupatta.name, seller_email.body)

    def test_rejected_order_sends_nothing(self):
        self.assertEqual(self.post(ORDERS_URL, {"address_id": self.address.id}).status_code, 400)

        self.assertEqual(mail.outbox, [])

    def test_delivery_failure_does_not_break_the_order(self):
        with mock.patch(DJANGO_SEND, side_effect=SMTPException), \
                self.assertLogs("src.notifications_app.services.email_service", "ERROR"):
            response = self.place_by_api()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Order.objects.count(), 1)

    def test_status_update_emails_the_seller(self):
        order = self.place((self.saree, 1), (self.dupatta, 1))

        self.post(seller_order_url(order.id, "confirm"), user=self.seller)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.seller.email])
        self.assertIn(OrderStatus.CONFIRMED.label.lower(), mail.outbox[0].subject)

    def test_customer_cancellation_emails_customer_and_affected_seller(self):
        order = self.place((self.saree, 1), (self.dupatta, 1))
        url = reverse("customer-orders:item-cancel", args=[order.id, self.item_of(order, self.saree).id])

        self.post(url, {"reason": "Ordered twice"})
        self.post(url, {"reason": "Ordered twice"})

        self.assertEqual([message.to for message in mail.outbox], [[self.customer.email], [self.seller.email]])
        self.assertIn("Ordered twice", self.emails_to(self.seller)[0].body)
        self.assertIn("Items cancelled", mail.outbox[0].subject)

    def test_seller_cancellation_emails_only_the_customer(self):
        order = self.place((self.saree, 1))

        self.post(seller_order_url(order.id, "cancel"), {"reason": "Out of stock"}, self.seller)

        self.assertEqual([message.to for message in mail.outbox], [[self.customer.email]])
        self.assertIn("was cancelled", mail.outbox[0].subject)
        self.assertIn("Out of stock", mail.outbox[0].body)
