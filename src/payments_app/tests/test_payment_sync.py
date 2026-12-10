from django.urls import reverse

from src.orders_app.models import OrderPaymentStatus
from src.orders_app.tests.helpers import order_url
from src.payments_app.models import PaymentStatus, PaymentTransaction, TransactionSource, TransactionType
from src.payments_app.tests.helpers import PAYMENTS_URL, PaymentApiTestCase, payment_entity


class PaymentSyncTests(PaymentApiTestCase):

    def sync(self, payment, user=None):
        self.authenticate(user or self.customer)
        return self.client.post(reverse("customer-payments:sync", args=[payment.id]))

    def gateway_attempts(self, *attempts):
        self.razorpay.order.payments.return_value = {"entity": "collection", "items": list(attempts)}

    def test_captured_attempt_is_recovered_after_an_interruption(self):
        payment = self.pending_payment()
        self.gateway_attempts(
            payment_entity(payment, "pay_first", status="failed", created_at=1),
            payment_entity(payment, "pay_second", status="captured", created_at=2),
        )

        response = self.sync(payment)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["payment"]["status"], PaymentStatus.SUCCESS)
        self.assertEqual(response.data["data"]["payment"]["razorpay_payment_id"], "pay_second")
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PAID)

    def test_no_attempts_leaves_payment_pending(self):
        payment = self.pending_payment()
        self.gateway_attempts()

        self.assertEqual(self.sync(payment).data["data"]["payment"]["status"], PaymentStatus.PENDING)

    def test_settled_payment_is_not_checked_again(self):
        payment = self.paid_payment()

        self.assertEqual(self.sync(payment).status_code, 200)
        self.razorpay.order.payments.assert_not_called()
        self.assertEqual(
            PaymentTransaction.objects.filter(transaction_type=TransactionType.PAYMENT_SUCCESS).count(), 1
        )

    def test_other_customer_cannot_sync(self):
        payment = self.pending_payment()

        self.assertEqual(self.sync(payment, self.other_customer).status_code, 404)

    def test_admin_can_sync_any_payment(self):
        payment = self.pending_payment()
        self.gateway_attempts(payment_entity(payment))
        self.authenticate(self.admin)

        response = self.client.post(reverse("payments:admin-sync", args=[payment.id]))

        self.assertEqual(response.data["data"]["payment"]["status"], PaymentStatus.SUCCESS)
        self.assertEqual(response.data["data"]["payment"]["transactions"][-1]["source"], TransactionSource.ADMIN)

    def test_customer_filters_payments_by_order(self):
        second_order = self.place((self.saree, 1))
        self.pending_payment()
        expected = self.pending_payment(second_order)

        response = self.client.get(PAYMENTS_URL, {"order": second_order.id})

        self.assertEqual([row["id"] for row in response.data["data"]["results"]], [expected.id])

    def test_order_reports_whether_it_can_be_paid(self):
        self.authenticate(self.customer)
        self.assertTrue(self.client.get(order_url(self.order.id)).data["data"]["order"]["is_payable"])

        self.paid_payment()

        order = self.client.get(order_url(self.order.id)).data["data"]["order"]
        self.assertFalse(order["is_payable"])
        self.assertEqual(order["payment_status"], OrderPaymentStatus.PAID)
