from datetime import timedelta

from django.utils import timezone

from src.payments_app.models import Payment, PaymentStatus
from src.payments_app.tests.helpers import (
    ADMIN_PAYMENTS_URL,
    PAYMENTS_URL,
    PaymentApiTestCase,
    admin_payment_url,
    payment_url,
)


class CustomerPaymentQueryTests(PaymentApiTestCase):

    def setUp(self):
        super().setUp()
        self.own_payment = self.paid_payment()
        other_order = self.place((self.dupatta, 1), customer=self.other_customer, address=self.other_address)
        self.other_payment = self.pending_payment_for(other_order, self.other_customer)

    def pending_payment_for(self, order, customer):
        response = self.initiate(order, customer)
        return Payment.objects.get(pk=response.data["data"]["payment"]["payment_id"])

    def test_customer_lists_only_own_payments(self):
        self.authenticate(self.customer)

        response = self.client.get(PAYMENTS_URL)

        self.assertEqual(response.status_code, 200)
        ids = [payment["id"] for payment in response.data["data"]["results"]]
        self.assertEqual(ids, [self.own_payment.id])
        self.assertNotIn("metadata", response.data["data"]["results"][0]["transactions"][0])

    def test_customer_cannot_view_another_customers_payment(self):
        self.authenticate(self.customer)

        response = self.client.get(payment_url(self.other_payment.id))

        self.assertEqual(response.status_code, 404)

    def test_customer_views_own_payment_with_history(self):
        self.authenticate(self.customer)

        response = self.client.get(payment_url(self.own_payment.id))

        self.assertEqual(response.status_code, 200)
        payment = response.data["data"]["payment"]
        self.assertEqual(payment["status"], PaymentStatus.SUCCESS)
        self.assertEqual(payment["order_number"], self.order.order_number)
        self.assertEqual(len(payment["transactions"]), 2)

    def test_unauthenticated_request_is_rejected(self):
        self.client.credentials()

        response = self.client.get(PAYMENTS_URL)

        self.assertEqual(response.status_code, 401)

    def test_customer_cannot_use_admin_endpoints(self):
        self.authenticate(self.customer)

        self.assertEqual(self.client.get(ADMIN_PAYMENTS_URL).status_code, 403)
        self.assertEqual(self.client.get(admin_payment_url(self.own_payment.id)).status_code, 403)

    def test_admin_lists_all_payments(self):
        self.authenticate(self.admin)

        response = self.client.get(ADMIN_PAYMENTS_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["count"], 2)
        self.assertIn("customer", response.data["data"]["results"][0])

    def test_admin_views_any_payment_with_metadata(self):
        self.authenticate(self.admin)

        response = self.client.get(admin_payment_url(self.other_payment.id))

        self.assertEqual(response.status_code, 200)
        self.assertIn("metadata", response.data["data"]["payment"]["transactions"][0])

    def test_admin_filters_and_searches(self):
        self.authenticate(self.admin)

        cases = {
            "status=SUCCESS": [self.own_payment.id],
            f"search={self.own_payment.razorpay_payment_id}": [self.own_payment.id],
            f"search={self.other_payment.razorpay_order_id}": [self.other_payment.id],
            f"search={self.other_payment.reference}": [self.other_payment.id],
            f"search={self.own_payment.id}": [self.own_payment.id],
            f"order_number={self.order.order_number}": [self.own_payment.id],
        }
        for query, expected_ids in cases.items():
            with self.subTest(query=query):
                response = self.client.get(f"{ADMIN_PAYMENTS_URL}?{query}")
                self.assertEqual([payment["id"] for payment in response.data["data"]["results"]], expected_ids)

    def test_admin_filters_by_date_range(self):
        self.authenticate(self.admin)
        today = timezone.now().date()
        tomorrow = today + timedelta(days=1)

        in_range = self.client.get(f"{ADMIN_PAYMENTS_URL}?date_from={today}&date_to={today}")
        out_of_range = self.client.get(f"{ADMIN_PAYMENTS_URL}?date_from={tomorrow}")
        invalid = self.client.get(f"{ADMIN_PAYMENTS_URL}?date_from={tomorrow}&date_to={today}")

        self.assertEqual(in_range.data["data"]["count"], 2)
        self.assertEqual(out_of_range.data["data"]["count"], 0)
        self.assertEqual(invalid.status_code, 400)
