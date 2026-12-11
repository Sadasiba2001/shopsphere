from razorpay.errors import ServerError

from src.inventory_app.models import Inventory
from src.orders_app.models import Order, OrderPaymentStatus, OrderStatus
from src.payments_app.models import Payment, PaymentStatus, PaymentTransaction, TransactionType
from src.payments_app.tests.helpers import FAILURE_URL, PaymentApiTestCase, payment_entity, payment_signature


class PaymentVerificationTests(PaymentApiTestCase):

    def test_valid_signature_and_captured_payment_marks_order_paid(self):
        payment = self.pending_payment()
        stock_before = Inventory.objects.get(product=self.saree).available_quantity
        self.razorpay.payment.fetch.return_value = payment_entity(payment)

        response = self.verify(payment)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["payment"]["status"], PaymentStatus.SUCCESS)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.razorpay_payment_id, "pay_test001")
        self.assertEqual(payment.method, "upi")
        self.assertIsNotNone(payment.paid_at)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)
        self.assertEqual(self.order.status, OrderStatus.PENDING)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, stock_before)
        transaction = PaymentTransaction.objects.get(payment=payment, transaction_type=TransactionType.PAYMENT_SUCCESS)
        self.assertNotIn("email", transaction.metadata)
        self.assertNotIn("contact", transaction.metadata)
        self.assertNotIn("vpa", transaction.metadata)

    def test_invalid_signature_is_rejected(self):
        payment = self.pending_payment()

        response = self.verify(payment, signature="0" * 64)

        self.assertEqual(response.status_code, 400)
        self.razorpay.payment.fetch.assert_not_called()
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)

    def test_signature_for_another_payment_is_rejected(self):
        payment = self.pending_payment()

        response = self.verify(payment, payment_id="pay_test002", signature=payment_signature(payment.razorpay_order_id, "pay_test001"))

        self.assertEqual(response.status_code, 400)

    def test_authorized_payment_is_not_marked_paid(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, status="authorized")

        response = self.verify(payment)

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PROCESSING)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.UNPAID)

    def test_amount_mismatch_is_rejected(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, amount=100)

        response = self.verify(payment)

        self.assertEqual(response.status_code, 409)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)

    def test_currency_mismatch_is_rejected(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, currency="USD")

        response = self.verify(payment)

        self.assertEqual(response.status_code, 409)

    def test_duplicate_verification_is_idempotent(self):
        payment = self.paid_payment()

        response = self.verify(payment)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.razorpay.payment.fetch.call_count, 1)
        self.assertEqual(
            PaymentTransaction.objects.filter(payment=payment, transaction_type=TransactionType.PAYMENT_SUCCESS).count(),
            1,
        )

    def test_customer_cannot_verify_another_customers_payment(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment)

        response = self.verify(payment, customer=self.other_customer)

        self.assertEqual(response.status_code, 404)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)

    def test_gateway_failure_during_verification_keeps_payment_pending(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.side_effect = ServerError("unavailable")

        response = self.verify(payment)

        self.assertEqual(response.status_code, 502)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)


class PaymentFailureTests(PaymentApiTestCase):

    def report_failure(self, payment, payment_id="pay_failed001"):
        self.authenticate(self.customer)
        body = {"razorpay_order_id": payment.razorpay_order_id, "razorpay_payment_id": payment_id}
        return self.client.post(FAILURE_URL, body, format="json")

    def test_failed_payment_is_recorded_from_gateway(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(
            payment,
            "pay_failed001",
            status="failed",
            error_code="BAD_REQUEST_ERROR",
            error_description="Payment was declined by the bank.",
        )

        response = self.report_failure(payment)

        self.assertEqual(response.status_code, 200, response.data)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.FAILED)
        self.assertEqual(payment.failure_reason, "Payment was declined by the bank.")
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.UNPAID)
        self.assertTrue(
            PaymentTransaction.objects.filter(payment=payment, transaction_type=TransactionType.PAYMENT_FAILURE).exists()
        )

    def test_failed_payment_can_be_retried_without_new_order_or_stock_change(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, "pay_failed001", status="failed")
        self.report_failure(payment)
        stock_before = Inventory.objects.get(product=self.saree).available_quantity

        response = self.initiate()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Payment.objects.filter(order=self.order).count(), 2)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, stock_before)

    def test_failure_cannot_overwrite_successful_payment(self):
        payment = self.paid_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, "pay_failed001", status="failed")

        response = self.report_failure(payment)

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)

    def test_failure_for_another_razorpay_order_is_rejected(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, status="failed", order_id="order_other")

        response = self.report_failure(payment)

        self.assertEqual(response.status_code, 409)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)

    def test_successful_retry_after_failure_marks_order_paid(self):
        payment = self.pending_payment()
        self.razorpay.payment.fetch.return_value = payment_entity(payment, "pay_failed001", status="failed")
        self.report_failure(payment)
        self.razorpay.payment.fetch.return_value = payment_entity(payment, "pay_test002")

        response = self.verify(payment, payment_id="pay_test002")

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)
        self.assertEqual(payment.failure_reason, "")
