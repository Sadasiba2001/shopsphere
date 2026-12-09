from django.test import override_settings

from src.orders_app.models import OrderPaymentStatus
from src.payments_app.models import PaymentStatus, PaymentTransaction, TransactionType, WebhookEvent, WebhookEventStatus
from src.payments_app.tests.helpers import KEY_SECRET, PaymentApiTestCase, payment_entity


class RazorpayWebhookTests(PaymentApiTestCase):

    def test_payment_captured_marks_order_paid(self):
        payment = self.pending_payment()

        response = self.send_webhook("payment.captured", "payment", payment_entity(payment))

        self.assertEqual(response.status_code, 200, response.data)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)
        self.assertEqual(WebhookEvent.objects.get().status, WebhookEventStatus.PROCESSED)
        self.razorpay.payment.fetch.assert_not_called()

    def test_invalid_signature_is_rejected(self):
        payment = self.pending_payment()

        response = self.send_webhook("payment.captured", "payment", payment_entity(payment), signature="0" * 64)

        self.assertEqual(response.status_code, 400)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)
        self.assertFalse(WebhookEvent.objects.exists())

    def test_api_key_secret_is_not_accepted_as_webhook_secret(self):
        payment = self.pending_payment()

        response = self.send_webhook("payment.captured", "payment", payment_entity(payment), secret=KEY_SECRET)

        self.assertEqual(response.status_code, 400)

    def test_duplicate_event_is_processed_once(self):
        payment = self.pending_payment()
        entity = payment_entity(payment)

        first = self.send_webhook("payment.captured", "payment", entity)
        second = self.send_webhook("payment.captured", "payment", entity)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["data"]["outcome"], "DUPLICATE")
        self.assertEqual(WebhookEvent.objects.count(), 1)
        self.assertEqual(
            PaymentTransaction.objects.filter(payment=payment, transaction_type=TransactionType.PAYMENT_SUCCESS).count(),
            1,
        )

    def test_capture_webhook_after_verification_is_idempotent(self):
        payment = self.paid_payment()

        response = self.send_webhook("payment.captured", "payment", payment_entity(payment))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            PaymentTransaction.objects.filter(payment=payment, transaction_type=TransactionType.PAYMENT_SUCCESS).count(),
            1,
        )

    def test_payment_failed_marks_payment_failed(self):
        payment = self.pending_payment()
        entity = payment_entity(payment, "pay_failed001", status="failed", error_description="Card declined.")

        response = self.send_webhook("payment.failed", "payment", entity)

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.FAILED)
        self.assertEqual(payment.failure_reason, "Card declined.")

    def test_failed_webhook_does_not_overwrite_success(self):
        payment = self.paid_payment()

        self.send_webhook("payment.failed", "payment", payment_entity(payment, "pay_failed001", status="failed"))

        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)

    def test_mismatched_amount_is_rejected_without_changes(self):
        payment = self.pending_payment()

        response = self.send_webhook("payment.captured", "payment", payment_entity(payment, amount=1))

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)
        self.assertEqual(WebhookEvent.objects.get().status, WebhookEventStatus.REJECTED)

    def test_unknown_payment_and_event_are_ignored(self):
        unknown = {"id": "pay_unknown", "order_id": "order_unknown", "amount": 100, "currency": "INR", "status": "captured"}

        payment_response = self.send_webhook("payment.captured", "payment", unknown, event_id="evt_a")
        other_response = self.send_webhook("order.paid", "order", {"id": "order_unknown"}, event_id="evt_b")

        self.assertEqual(payment_response.data["data"]["outcome"], WebhookEventStatus.IGNORED)
        self.assertEqual(other_response.data["data"]["outcome"], WebhookEventStatus.IGNORED)

    def test_missing_webhook_secret_returns_configuration_error(self):
        payment = self.pending_payment()

        with override_settings(RAZORPAY_WEBHOOK_SECRET=""):
            response = self.send_webhook("payment.captured", "payment", payment_entity(payment))

        self.assertEqual(response.status_code, 503)
