from decimal import Decimal

from django.core import mail
from django.urls import reverse
from razorpay.errors import ServerError

from src.orders_app.models import Order, OrderPaymentStatus, OrderStatus
from src.payments_app.models import (
    Payment,
    PaymentStatus,
    PaymentTransaction,
    Refund,
    RefundStatus,
    TransactionType,
    WebhookEventStatus,
)
from src.payments_app.services.payment_policy import to_paise
from src.payments_app.tests.helpers import PaymentApiTestCase, payment_entity

FIRST_PAYMENT_ID = "pay_first"
DUPLICATE_PAYMENT_ID = "pay_duplicate"


def dashboard_refund(payment, status="processed", refund_id="rfnd_dashboard", **overrides):
    return {
        "id": refund_id,
        "entity": "refund",
        "payment_id": payment.razorpay_payment_id,
        "amount": to_paise(payment.amount),
        "currency": "INR",
        "receipt": None,
        "notes": [],
        "status": status,
        **overrides,
    }


class DuplicatePaymentTestCase(PaymentApiTestCase):

    def duplicate_payment(self):
        duplicate = self.pending_payment()
        Order.objects.filter(pk=self.order.pk).update(total_amount=self.order.total_amount + 1)
        first = self.pending_payment()
        Order.objects.filter(pk=self.order.pk).update(total_amount=self.order.total_amount)
        Payment.objects.filter(pk=first.pk).update(amount=self.order.total_amount)
        first.refresh_from_db()
        self.capture(first, FIRST_PAYMENT_ID)
        self.capture(duplicate, DUPLICATE_PAYMENT_ID)
        first.refresh_from_db()
        duplicate.refresh_from_db()
        self.assertEqual((first.status, first.is_duplicate), (PaymentStatus.SUCCESS, False))
        self.assertEqual((duplicate.status, duplicate.is_duplicate), (PaymentStatus.PROCESSING, True))
        return first, duplicate

    def capture(self, payment, payment_id):
        self.send_webhook("payment.captured", "payment", payment_entity(payment, payment_id), event_id=f"evt_{payment_id}")

    def gateway_reports(self, payment, *refunds, status="refunded", **overrides):
        entity = payment_entity(payment, payment.razorpay_payment_id, status=status, **overrides)
        self.razorpay.order.payments.return_value = {"items": [entity]}
        self.razorpay.payment.fetch_multiple_refund.return_value = {"items": list(refunds)}

    def admin_sync(self, payment):
        self.authenticate(self.admin)
        response = self.client.post(reverse("payments:admin-sync", args=[payment.id]))
        payment.refresh_from_db()
        return response


class DuplicatePaymentTests(DuplicatePaymentTestCase):

    def test_verified_refund_closes_the_duplicate_only(self):
        first, duplicate = self.duplicate_payment()
        self.gateway_reports(duplicate, dashboard_refund(duplicate))

        response = self.admin_sync(duplicate)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(duplicate.status, PaymentStatus.REFUNDED)
        self.assertTrue(response.data["data"]["payment"]["is_duplicate"])
        self.assertNotIn("Refund this payment", duplicate.failure_reason)
        refund = Refund.objects.get()
        self.assertEqual(
            (refund.payment, refund.status, refund.amount, refund.razorpay_refund_id),
            (duplicate, RefundStatus.PROCESSED, duplicate.amount, "rfnd_dashboard"),
        )
        first.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(first.status, PaymentStatus.SUCCESS)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)

    def test_repeated_checks_record_the_refund_once(self):
        _, duplicate = self.duplicate_payment()
        self.gateway_reports(duplicate, dashboard_refund(duplicate))

        self.admin_sync(duplicate)
        self.admin_sync(duplicate)
        self.send_webhook("refund.processed", "refund", dashboard_refund(duplicate), event_id="evt_refund")

        self.assertEqual(Refund.objects.count(), 1)
        self.assertEqual(PaymentTransaction.objects.filter(transaction_type=TransactionType.REFUND_SUCCESS).count(), 1)

    def test_refund_that_is_not_complete_keeps_the_duplicate_open(self):
        _, duplicate = self.duplicate_payment()
        half = to_paise(duplicate.amount) // 2
        cases = {
            "no refund": [],
            "failed": [dashboard_refund(duplicate, "failed", "rfnd_failed")],
            "unknown status": [dashboard_refund(duplicate, "mystery", "rfnd_unknown")],
            "other payment": [dashboard_refund(duplicate, refund_id="rfnd_other", payment_id="pay_other")],
            "other currency": [dashboard_refund(duplicate, refund_id="rfnd_usd", currency="USD")],
            "partial": [dashboard_refund(duplicate, refund_id="rfnd_half", amount=half)],
            "pending": [dashboard_refund(duplicate, "pending", "rfnd_pending", amount=half)],
        }
        for name, refunds in cases.items():
            with self.subTest(name):
                self.gateway_reports(duplicate, *refunds, status="captured")
                self.assertEqual(self.admin_sync(duplicate).status_code, 200)
                self.assertEqual(duplicate.status, PaymentStatus.PROCESSING)

        self.assertEqual(
            list(Refund.objects.values_list("status", flat=True)), [RefundStatus.PROCESSED, RefundStatus.PENDING]
        )
        self.gateway_reports(duplicate, dashboard_refund(duplicate, refund_id="rfnd_pending", amount=half))
        self.admin_sync(duplicate)
        self.assertEqual(duplicate.status, PaymentStatus.REFUNDED)

    def test_mismatched_payment_and_gateway_failures_change_nothing(self):
        _, duplicate = self.duplicate_payment()
        self.gateway_reports(duplicate, dashboard_refund(duplicate), amount=1)
        self.assertEqual(self.admin_sync(duplicate).status_code, 409)

        self.gateway_reports(duplicate, dashboard_refund(duplicate))
        self.razorpay.payment.fetch_multiple_refund.side_effect = ServerError("unavailable")
        self.assertEqual(self.admin_sync(duplicate).status_code, 502)

        self.assertEqual(duplicate.status, PaymentStatus.PROCESSING)
        self.assertFalse(Refund.objects.exists())

    def test_signed_webhook_closes_the_duplicate(self):
        _, duplicate = self.duplicate_payment()
        refund = dashboard_refund(duplicate)
        forged = self.send_webhook("refund.processed", "refund", refund, event_id="evt_forged", signature="0" * 64)
        duplicate.refresh_from_db()
        self.assertEqual((forged.status_code, duplicate.status), (400, PaymentStatus.PROCESSING))

        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.send_webhook("refund.processed", "refund", refund, event_id="evt_refund")

        self.assertEqual(response.data["data"]["outcome"], WebhookEventStatus.PROCESSED)
        duplicate.refresh_from_db()
        self.assertEqual(duplicate.status, PaymentStatus.REFUNDED)
        self.assertEqual([message.to for message in mail.outbox], [[self.customer.email]])

        self.capture(duplicate, "pay_replayed")
        duplicate.refresh_from_db()
        self.assertEqual(duplicate.status, PaymentStatus.REFUNDED)

    def test_refund_webhook_for_an_unknown_payment_is_ignored(self):
        _, duplicate = self.duplicate_payment()
        refund = dashboard_refund(duplicate, payment_id="pay_unknown")

        response = self.send_webhook("refund.processed", "refund", refund, event_id="evt_refund")

        self.assertEqual(response.data["data"]["outcome"], WebhookEventStatus.IGNORED)
        self.assertFalse(Refund.objects.exists())

    def test_duplicate_refunded_before_its_capture_was_recorded(self):
        first = self.paid_payment(payment_id=FIRST_PAYMENT_ID)
        missed = Payment.objects.create(
            reference="PAY-MISSED",
            order=self.order,
            customer=self.customer,
            razorpay_order_id="order_missed",
            razorpay_payment_id=DUPLICATE_PAYMENT_ID,
            amount=first.amount,
            status=PaymentStatus.PROCESSING,
        )
        self.gateway_reports(missed, dashboard_refund(missed))

        self.assertEqual(self.admin_sync(missed).status_code, 200)

        self.assertEqual((missed.status, missed.is_duplicate), (PaymentStatus.REFUNDED, True))
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)

    def test_later_refunds_use_the_original_payment(self):
        first, duplicate = self.duplicate_payment()
        self.gateway_reports(duplicate, dashboard_refund(duplicate))
        self.admin_sync(duplicate)
        self.razorpay.payment.refund.return_value = {"id": "rfnd_cancel", "status": "processed"}

        self.authenticate(self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("customer-orders:cancel", args=[self.order.id]), {}, format="json")

        self.order.refresh_from_db()
        first.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.CANCELLED)
        self.assertEqual(self.razorpay.payment.refund.call_args.args[0], FIRST_PAYMENT_ID)
        self.assertEqual(first.status, PaymentStatus.REFUNDED)

    def test_duplicate_cannot_be_refunded_twice_from_the_app(self):
        _, duplicate = self.duplicate_payment()
        self.assertEqual(self.refund(duplicate).status_code, 409)
        self.gateway_reports(duplicate, dashboard_refund(duplicate))
        self.admin_sync(duplicate)

        self.assertEqual(self.refund(duplicate).status_code, 409)
        self.razorpay.payment.refund.assert_not_called()


class DashboardRefundTests(DuplicatePaymentTestCase):

    def test_dashboard_refund_of_a_normal_payment_is_recorded(self):
        payment = self.paid_payment()
        half = to_paise(payment.amount) // 2
        self.gateway_reports(payment, dashboard_refund(payment, amount=half))

        self.admin_sync(payment)

        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PARTIALLY_REFUNDED)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PARTIALLY_REFUNDED)
        self.assertEqual(Refund.objects.get().amount, Decimal(half) / 100)

    def test_app_refund_without_a_receipt_is_matched_by_its_notes(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.return_value = {"id": "rfnd_app", "status": "pending"}
        self.refund(payment)
        refund = Refund.objects.get()
        Refund.objects.filter(pk=refund.pk).update(razorpay_refund_id=None)
        entity = dashboard_refund(payment, refund_id="rfnd_app", notes={"refund_reference": refund.reference})
        self.gateway_reports(payment, entity)

        self.admin_sync(payment)

        refund.refresh_from_db()
        self.assertEqual(Refund.objects.count(), 1)
        self.assertEqual((refund.status, refund.razorpay_refund_id), (RefundStatus.PROCESSED, "rfnd_app"))
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)
