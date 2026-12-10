from decimal import Decimal

import requests
from django.urls import reverse
from razorpay.errors import BadRequestError

from src.cart_app.tests.helpers import put_in_cart
from src.coupons_app.tests.helpers import create_coupon
from src.orders_app.models import OrderPaymentStatus, OrderStatus
from src.orders_app.services.order_placement_service import OrderPlacementService
from src.orders_app.tests.helpers import order_url, seller_order_url
from src.payments_app.models import PaymentStatus, Refund, RefundStatus, RefundTrigger
from src.payments_app.tests.helpers import PaymentApiTestCase, payment_entity


class CancellationRefundTests(PaymentApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 1), (self.dupatta, 1))
        self.saree_item = self.item_of(self.order, self.saree)
        self.dupatta_item = self.item_of(self.order, self.dupatta)
        self.total = self.order.total_amount
        self.refunds_sent = 0
        self.razorpay.payment.refund.side_effect = self._gateway_refund

    def _gateway_refund(self, razorpay_payment_id, data, **options):
        self.refunds_sent += 1
        return {"id": f"rfnd_{self.refunds_sent}", "amount": data["amount"], "status": "processed"}

    def cancel(self, url, body=None, user=None):
        self.authenticate(user or self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, body or {}, format="json")

    def cancel_item(self, item):
        return self.cancel(reverse("customer-orders:item-cancel", args=[self.order.id, item.id]))

    def test_cancelled_item_bought_with_a_coupon_refunds_what_was_paid_for_it(self):
        create_coupon()
        put_in_cart(self.customer, self.saree, 1)
        put_in_cart(self.customer, self.dupatta, 1)
        self.order = OrderPlacementService().place_order(self.customer, self.address.id, coupon_code="SAVE10")
        self.paid_payment()
        item = self.item_of(self.order, self.saree)

        self.cancel_item(item)

        self.assertGreater(item.coupon_discount, 0)
        self.assertEqual(Refund.objects.get().amount, item.item_total - item.coupon_discount)

    def test_cancelling_one_paid_item_refunds_only_that_item(self):
        payment = self.paid_payment()

        response = self.cancel_item(self.saree_item)

        self.assertEqual(response.status_code, 200, response.data)
        refund = Refund.objects.get()
        self.assertEqual(refund.amount, self.saree_item.item_total)
        self.assertEqual(refund.trigger, RefundTrigger.CANCELLATION)
        self.assertEqual(refund.requested_by, self.customer)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PARTIALLY_REFUNDED)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PARTIALLY_REFUNDED)

    def test_cancelling_the_rest_refunds_the_remainder_once(self):
        payment = self.paid_payment()
        self.cancel_item(self.saree_item)

        self.cancel(order_url(self.order.id, "cancel"))
        repeated = self.cancel(order_url(self.order.id, "cancel"))

        self.assertEqual(repeated.status_code, 409)
        self.assertEqual(sum(refund.amount for refund in Refund.objects.all()), self.total)
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.REFUNDED)
        self.assertEqual(self.order.status, OrderStatus.CANCELLED)

    def test_seller_cancellation_refunds_the_customer(self):
        self.paid_payment()

        response = self.cancel(seller_order_url(self.order.id, "cancel"), {"reason": "Out of stock"}, self.seller)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Refund.objects.get().requested_by, self.seller)

    def test_unpaid_order_creates_no_refund(self):
        self.cancel_item(self.saree_item)

        self.assertFalse(Refund.objects.exists())
        self.razorpay.payment.refund.assert_not_called()

    def test_gateway_problems_never_undo_the_cancellation(self):
        self.paid_payment()
        cases = (
            (self.saree_item, BadRequestError("Insufficient balance."), RefundStatus.FAILED),
            (self.dupatta_item, requests.Timeout("timed out"), RefundStatus.PENDING),
        )
        for item, error, expected in cases:
            with self.subTest(expected=expected):
                self.razorpay.payment.refund.side_effect = error

                with self.assertLogs("src.payments_app", "WARNING"):
                    response = self.cancel_item(item)

                self.assertEqual(response.status_code, 200)
                item.refresh_from_db()
                self.assertEqual(item.status, OrderStatus.CANCELLED)
                self.assertEqual(Refund.objects.last().status, expected)

    def test_missing_configuration_leaves_a_failed_refund_to_retry(self):
        self.paid_payment()
        with self.settings(RAZORPAY_KEY_SECRET=""), self.assertLogs("src.payments_app", "WARNING"):
            self.cancel_item(self.saree_item)
        failed = Refund.objects.get()
        self.assertEqual(failed.status, RefundStatus.FAILED)
        retry_url = reverse("payments:admin-refund-retry", args=[failed.id])
        self.authenticate(self.admin)

        first = self.client.post(retry_url)
        second = self.client.post(retry_url)

        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(Decimal(first.data["data"]["refund"]["amount"]), self.saree_item.item_total)
        self.assertEqual(second.status_code, 409)

    def test_payment_captured_after_a_cancellation_is_refunded(self):
        payment = self.pending_payment()
        self.cancel(order_url(self.order.id, "cancel"))

        with self.captureOnCommitCallbacks(execute=True):
            self.send_webhook("payment.captured", "payment", payment_entity(payment))

        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)
        self.assertEqual(Refund.objects.get().amount, self.total)

    def test_new_payment_uses_the_reduced_total(self):
        first = self.pending_payment()
        self.cancel_item(self.saree_item)

        second = self.pending_payment()

        self.assertNotEqual(first.id, second.id)
        self.assertEqual(second.amount, self.total - self.saree_item.item_total)
