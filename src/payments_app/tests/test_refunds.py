from decimal import Decimal

import requests
from razorpay.errors import BadRequestError

from src.inventory_app.models import Inventory
from src.orders_app.models import OrderPaymentStatus
from src.payments_app.models import PaymentStatus, PaymentTransaction, Refund, RefundStatus, TransactionType
from src.payments_app.tests.helpers import PaymentApiTestCase, refund_entity


class RefundTests(PaymentApiTestCase):

    def setUp(self):
        super().setUp()
        self.razorpay.payment.refund.side_effect = self._gateway_refund
        self.gateway_refund_status = "processed"
        self.refund_counter = 0

    def _gateway_refund(self, razorpay_payment_id, data, **options):
        self.refund_counter += 1
        return {
            "id": f"rfnd_test{self.refund_counter:03d}",
            "entity": "refund",
            "payment_id": razorpay_payment_id,
            "amount": data["amount"],
            "currency": "INR",
            "receipt": data["receipt"],
            "status": self.gateway_refund_status,
        }

    def test_full_refund_without_amount_refunds_remaining_balance(self):
        payment = self.paid_payment()
        stock_before = Inventory.objects.get(product=self.saree).available_quantity

        response = self.refund(payment)

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["data"]["refund"]["status"], RefundStatus.PROCESSED)
        self.assertEqual(self.razorpay.payment.refund.call_args.args[1]["amount"], 239998)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.REFUNDED)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, stock_before)
        types = list(PaymentTransaction.objects.filter(refund__isnull=False).values_list("transaction_type", flat=True))
        self.assertEqual(types, [TransactionType.REFUND_INITIATED, TransactionType.REFUND_SUCCESS])

    def test_partial_refunds_within_captured_amount(self):
        payment = self.paid_payment()

        first = self.refund(payment, "500.00")
        second = self.refund(payment, "899.98")

        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(second.status_code, 201, second.data)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PARTIALLY_REFUNDED)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PARTIALLY_REFUNDED)

        final = self.refund(payment, "1000.00")

        self.assertEqual(final.status_code, 201, final.data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)

    def test_refund_exceeding_captured_amount_is_rejected(self):
        payment = self.paid_payment()
        self.refund(payment, "2000.00")

        response = self.refund(payment, "400.00")

        self.assertEqual(response.status_code, 400)
        self.assertIn("amount", response.data["errors"])
        self.assertEqual(Refund.objects.count(), 1)
        self.assertEqual(self.razorpay.payment.refund.call_count, 1)

    def test_unpaid_payment_cannot_be_refunded(self):
        payment = self.pending_payment()

        response = self.refund(payment, "100.00")

        self.assertEqual(response.status_code, 409)
        self.razorpay.payment.refund.assert_not_called()

    def test_non_admin_cannot_refund(self):
        payment = self.paid_payment()

        customer_response = self.refund(payment, "100.00", user=self.customer)
        seller_response = self.refund(payment, "100.00", user=self.seller)

        self.assertEqual(customer_response.status_code, 403)
        self.assertEqual(seller_response.status_code, 403)
        self.razorpay.payment.refund.assert_not_called()

    def test_gateway_rejection_marks_refund_failed_and_releases_amount(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.side_effect = BadRequestError("The refund amount is invalid.")

        response = self.refund(payment, "100.00")

        self.assertEqual(response.status_code, 502)
        refund = Refund.objects.get()
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(refund.status, RefundStatus.FAILED)
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)
        self.assertTrue(PaymentTransaction.objects.filter(transaction_type=TransactionType.REFUND_FAILURE).exists())

    def test_unreachable_gateway_keeps_refund_pending(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.side_effect = requests.Timeout("timed out")

        response = self.refund(payment, "100.00")

        self.assertEqual(response.status_code, 502)
        payment.refresh_from_db()
        self.assertEqual(Refund.objects.get().status, RefundStatus.PENDING)
        self.assertEqual(payment.status, PaymentStatus.REFUND_PENDING)

    def test_pending_refund_is_completed_by_webhook(self):
        payment = self.paid_payment()
        self.gateway_refund_status = "pending"
        self.refund(payment, "100.00")
        refund = Refund.objects.get()
        payment.refresh_from_db()
        self.assertEqual(refund.status, RefundStatus.PENDING)
        self.assertEqual(payment.status, PaymentStatus.REFUND_PENDING)

        response = self.send_webhook("refund.processed", "refund", refund_entity(refund, refund.razorpay_refund_id))

        self.assertEqual(response.status_code, 200, response.data)
        refund.refresh_from_db()
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(refund.status, RefundStatus.PROCESSED)
        self.assertEqual(payment.status, PaymentStatus.PARTIALLY_REFUNDED)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PARTIALLY_REFUNDED)

    def test_refund_failed_webhook_releases_amount(self):
        payment = self.paid_payment()
        self.gateway_refund_status = "pending"
        self.refund(payment, "100.00")
        refund = Refund.objects.get()

        self.send_webhook("refund.failed", "refund", refund_entity(refund, refund.razorpay_refund_id, status="failed"))

        refund.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(refund.status, RefundStatus.FAILED)
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)
        self.assertEqual(self.refund(payment).status_code, 201)
        self.assertEqual(Refund.objects.last().amount, Decimal("2399.98"))

    def test_duplicate_refund_webhook_is_idempotent(self):
        payment = self.paid_payment()
        self.refund(payment, "100.00")
        refund = Refund.objects.get()
        entity = refund_entity(refund, refund.razorpay_refund_id)

        self.send_webhook("refund.processed", "refund", entity, event_id="evt_r1")
        self.send_webhook("refund.processed", "refund", entity, event_id="evt_r2")

        self.assertEqual(PaymentTransaction.objects.filter(transaction_type=TransactionType.REFUND_SUCCESS).count(), 1)
