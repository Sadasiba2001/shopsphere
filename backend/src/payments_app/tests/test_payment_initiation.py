from decimal import Decimal

import requests
from django.test import SimpleTestCase, override_settings
from razorpay.errors import BadRequestError

from src.inventory_app.models import Inventory
from src.orders_app.models import Order, OrderPaymentStatus, OrderStatus
from src.payments_app.models import Payment, PaymentStatus, PaymentTransaction, TransactionType
from src.payments_app.services.payment_policy import to_paise
from src.payments_app.tests.helpers import INITIATE_URL, KEY_ID, KEY_SECRET, PaymentApiTestCase


class AmountConversionTests(SimpleTestCase):

    def test_rupees_are_converted_to_paise(self):
        self.assertEqual(to_paise(Decimal("1500.00")), 150000)
        self.assertEqual(to_paise(Decimal("1199.99")), 119999)
        self.assertEqual(to_paise(Decimal("0.01")), 1)


class PaymentInitiationTests(PaymentApiTestCase):

    def test_initiate_creates_razorpay_order_and_pending_payment(self):
        response = self.initiate()

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]["payment"]
        self.assertEqual(data["amount"], 239998)
        self.assertEqual(data["currency"], "INR")
        self.assertEqual(data["status"], PaymentStatus.PENDING)
        self.assertEqual(data["razorpay_key_id"], KEY_ID)
        self.assertEqual(data["razorpay_order_id"], "order_test001")
        self.assertNotIn(KEY_SECRET, str(response.data))
        payload = self.razorpay.order.create.call_args.args[0]
        self.assertEqual(payload["amount"], 239998)
        self.assertEqual(payload["currency"], "INR")
        payment = Payment.objects.get(pk=data["payment_id"])
        self.assertEqual(payment.amount, self.order.total_amount)
        self.assertEqual(payload["receipt"], payment.reference)
        self.assertTrue(
            PaymentTransaction.objects.filter(payment=payment, transaction_type=TransactionType.PAYMENT_INITIATED).exists()
        )

    def test_client_cannot_submit_amount(self):
        self.authenticate(self.customer)
        response = self.client.post(INITIATE_URL, {"order_id": self.order.id, "amount": 1}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("amount", response.data["errors"])
        self.razorpay.order.create.assert_not_called()

    def test_other_customers_order_is_not_found(self):
        response = self.initiate(customer=self.other_customer)

        self.assertEqual(response.status_code, 404)
        self.razorpay.order.create.assert_not_called()

    def test_seller_cannot_initiate_payment(self):
        response = self.initiate(customer=self.seller)

        self.assertEqual(response.status_code, 403)

    def test_repeat_initiation_reuses_pending_payment(self):
        first = self.initiate()
        second = self.initiate()

        self.assertEqual(second.status_code, 200, second.data)
        self.assertEqual(first.data["data"]["payment"]["payment_id"], second.data["data"]["payment"]["payment_id"])
        self.assertEqual(self.razorpay.order.create.call_count, 1)

    def test_paid_order_cannot_be_paid_again(self):
        self.paid_payment()

        response = self.initiate()

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Payment.objects.filter(order=self.order).count(), 1)

    def test_cancelled_order_cannot_be_paid(self):
        Order.objects.filter(pk=self.order.id).update(status=OrderStatus.CANCELLED)

        response = self.initiate()

        self.assertEqual(response.status_code, 409)
        self.razorpay.order.create.assert_not_called()

    def test_gateway_rejection_returns_bad_gateway_and_saves_nothing(self):
        self.razorpay.order.create.side_effect = BadRequestError("Amount exceeds maximum amount allowed.")

        response = self.initiate()

        self.assertEqual(response.status_code, 502)
        self.assertFalse(Payment.objects.exists())

    def test_unreachable_gateway_returns_bad_gateway(self):
        self.razorpay.order.create.side_effect = requests.ConnectionError("down")

        response = self.initiate()

        self.assertEqual(response.status_code, 502)
        self.assertFalse(Payment.objects.exists())

    def test_initiation_does_not_change_order_or_stock(self):
        stock_before = Inventory.objects.get(product=self.saree).available_quantity

        self.initiate()

        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.UNPAID)
        self.assertEqual(self.order.status, OrderStatus.PENDING)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, stock_before)


class PaymentConfigurationTests(PaymentApiTestCase):

    def test_missing_credentials_return_configuration_error(self):
        with override_settings(RAZORPAY_KEY_SECRET=""):
            response = self.initiate()

        self.assertEqual(response.status_code, 503)
        self.assertFalse(Payment.objects.exists())

    def test_test_mode_is_disabled_in_production(self):
        with override_settings(RAZORPAY_TEST_MODE_ENABLED=False):
            response = self.initiate()

        self.assertEqual(response.status_code, 503)
        self.razorpay.order.create.assert_not_called()

    def test_live_keys_are_refused(self):
        with override_settings(RAZORPAY_KEY_ID="rzp_live_key123"):
            response = self.initiate()

        self.assertEqual(response.status_code, 503)
        self.razorpay.order.create.assert_not_called()
