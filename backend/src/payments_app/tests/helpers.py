import hashlib
import hmac
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import override_settings
from django.urls import reverse
from razorpay.utility.utility import Utility

from src.orders_app.tests.helpers import OrderApiTestCase
from src.payments_app.models import Payment
from src.payments_app.services.payment_policy import to_paise

KEY_ID = "rzp_test_key123"
KEY_SECRET = "test-key-secret-value"
WEBHOOK_SECRET = "test-webhook-secret-value"
RAZORPAY_SETTINGS = {
    "RAZORPAY_TEST_MODE_ENABLED": True,
    "RAZORPAY_KEY_ID": KEY_ID,
    "RAZORPAY_KEY_SECRET": KEY_SECRET,
    "RAZORPAY_WEBHOOK_SECRET": WEBHOOK_SECRET,
    "RAZORPAY_TIMEOUT": 5,
}

PAYMENTS_URL = reverse("customer-payments:list")
INITIATE_URL = reverse("customer-payments:initiate")
VERIFY_URL = reverse("customer-payments:verify")
FAILURE_URL = reverse("customer-payments:failure")
WEBHOOK_URL = reverse("payments:razorpay-webhook")
ADMIN_PAYMENTS_URL = reverse("payments:admin-list")
ADMIN_REFUNDS_URL = reverse("payments:admin-refunds")


def payment_url(payment_id):
    return reverse("customer-payments:detail", args=[payment_id])


def admin_payment_url(payment_id):
    return reverse("payments:admin-detail", args=[payment_id])


def hmac_signature(message, secret):
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


def payment_signature(razorpay_order_id, razorpay_payment_id):
    return hmac_signature(f"{razorpay_order_id}|{razorpay_payment_id}", KEY_SECRET)


def payment_entity(payment, payment_id="pay_test001", status="captured", **overrides):
    entity = {
        "id": payment_id,
        "entity": "payment",
        "order_id": payment.razorpay_order_id,
        "amount": to_paise(payment.amount),
        "currency": "INR",
        "status": status,
        "method": "upi",
        "captured": status == "captured",
        "email": "buyer@example.com",
        "contact": "+919999999999",
        "vpa": "buyer@upi",
    }
    entity.update(overrides)
    return entity


def refund_entity(refund, refund_id="rfnd_test001", status="processed", **overrides):
    entity = {
        "id": refund_id,
        "entity": "refund",
        "payment_id": refund.payment.razorpay_payment_id,
        "amount": to_paise(refund.amount),
        "currency": "INR",
        "receipt": refund.reference,
        "status": status,
    }
    entity.update(overrides)
    return entity


class FakeRazorpay:

    def __init__(self):
        self.order = MagicMock()
        self.payment = MagicMock()
        self.refund = MagicMock()
        self.order.create.side_effect = self._create_order
        self.created_orders = 0

    def client(self, auth=None, **options):
        client = SimpleNamespace(auth=auth, order=self.order, payment=self.payment, refund=self.refund)
        client.utility = Utility(client)
        return client

    def _create_order(self, data, **options):
        self.created_orders += 1
        return {
            "id": f"order_test{self.created_orders:03d}",
            "entity": "order",
            "amount": data["amount"],
            "currency": data["currency"],
            "receipt": data["receipt"],
            "status": "created",
        }


class PaymentApiTestCase(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        settings_override = override_settings(**RAZORPAY_SETTINGS)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        self.razorpay = FakeRazorpay()
        client_patch = patch("src.payments_app.services.razorpay_gateway.razorpay.Client", side_effect=self.razorpay.client)
        client_patch.start()
        self.addCleanup(client_patch.stop)
        self.order = self.place((self.saree, 2))

    def initiate(self, order=None, customer=None):
        self.authenticate(customer or self.customer)
        return self.client.post(INITIATE_URL, {"order_id": (order or self.order).id}, format="json")

    def pending_payment(self, order=None):
        response = self.initiate(order)
        self.assertIn(response.status_code, (200, 201), response.data)
        return Payment.objects.get(pk=response.data["data"]["payment"]["payment_id"])

    def verify(self, payment, payment_id="pay_test001", signature=None, customer=None):
        self.authenticate(customer or self.customer)
        body = {
            "razorpay_order_id": payment.razorpay_order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature or payment_signature(payment.razorpay_order_id, payment_id),
        }
        return self.client.post(VERIFY_URL, body, format="json")

    def paid_payment(self, order=None, payment_id="pay_test001"):
        payment = self.pending_payment(order)
        self.razorpay.payment.fetch.return_value = payment_entity(payment, payment_id)
        response = self.verify(payment, payment_id)
        self.assertEqual(response.status_code, 200, response.data)
        payment.refresh_from_db()
        return payment

    def send_webhook(self, event, entity_name, entity, event_id="evt_test001", signature=None, secret=WEBHOOK_SECRET):
        body = json.dumps({"entity": "event", "event": event, "payload": {entity_name: {"entity": entity}}})
        self.client.credentials()
        return self.client.post(
            WEBHOOK_URL,
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature or hmac_signature(body, secret),
            HTTP_X_RAZORPAY_EVENT_ID=event_id,
        )

    def refund(self, payment, amount=None, reason="Customer cancellation", user=None):
        self.authenticate(user or self.admin)
        body = {"payment_id": payment.id, "reason": reason}
        if amount is not None:
            body["amount"] = amount
        return self.client.post(ADMIN_REFUNDS_URL, body, format="json")
