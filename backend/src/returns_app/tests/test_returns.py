from datetime import timedelta
from decimal import Decimal

import requests
from django.core import mail
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from razorpay.errors import BadRequestError

from src.cart_app.tests.helpers import put_in_cart
from src.coupons_app.tests.helpers import create_coupon
from src.inventory_app.models import Inventory, MovementType, StockMovement
from src.orders_app.models import OrderPaymentStatus, OrderStatus, OrderStatusHistory
from src.orders_app.services.order_placement_service import OrderPlacementService
from src.payments_app.models import Refund, RefundStatus, RefundTrigger
from src.payments_app.tests.helpers import PaymentApiTestCase
from src.returns_app.models import ReturnReason, ReturnRequest, ReturnStatus

RETURNS_URL = reverse("customer-returns:collection")
SELLER_RETURNS_URL = reverse("returns:seller-list")
ADMIN_RETURNS_URL = reverse("returns:admin-list")
DELIVERY_STEPS = ("confirm", "process", "ship", "deliver")


class ReturnApiTestCase(PaymentApiTestCase):

    def setUp(self):
        super().setUp()
        self.refunds_sent = 0
        self.razorpay.payment.refund.side_effect = self._gateway_refund
        self.order = self.place((self.saree, 2), (self.dupatta, 1))
        self.payment = self.paid_payment()
        self.advance(self.seller, self.order, *DELIVERY_STEPS)
        self.item = self.item_of(self.order, self.saree)

    def _gateway_refund(self, razorpay_payment_id, data, **options):
        self.refunds_sent += 1
        return {"id": f"rfnd_{self.refunds_sent}", "amount": data["amount"], "status": "processed"}

    def post(self, user, url, body=None):
        self.authenticate(user)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, body or {}, format="json")

    def get(self, user, url, params=None):
        self.authenticate(user)
        return self.client.get(url, params)

    def request_return(self, item=None, user=None, **overrides):
        body = {"order_item_id": (item or self.item).id, "reason": "DAMAGED", "details": "Torn border", **overrides}
        return self.post(user or self.customer, RETURNS_URL, body)

    def requested_return(self):
        response = self.request_return()
        self.assertEqual(response.status_code, 201, response.data)
        return ReturnRequest.objects.get(pk=response.data["data"]["return_request"]["id"])

    def admin_action(self, return_request, action, body=None):
        return self.post(self.admin, reverse(f"returns:admin-{action}", args=[return_request.id]), body)

    def seller_action_on(self, return_request, action, body=None, seller=None):
        return self.post(seller or self.seller, reverse(f"returns:seller-{action}", args=[return_request.id]), body)

    def approved_return(self):
        return_request = self.requested_return()
        self.assertEqual(self.admin_action(return_request, "approve").status_code, 200)
        return return_request

    def stock(self):
        return Inventory.objects.get(product=self.saree).available_quantity


class ReturnRequestTests(ReturnApiTestCase):

    def test_customer_requests_a_return_for_a_delivered_item(self):
        response = self.request_return()

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]["return_request"]
        self.assertEqual(data["status"], ReturnStatus.REQUESTED)
        self.assertEqual(data["refund_amount"], str(self.item.item_total))
        self.assertEqual(data["actions"], ["cancel"])
        self.assertIsNone(data["refund"])
        self.assertEqual([entry["changed_by_role"] for entry in data["history"]], ["CUSTOMER"])

    def test_item_that_is_not_delivered_is_rejected(self):
        response = self.request_return(self.item_of(self.order, self.dupatta))

        self.assertEqual(response.status_code, 409)
        self.assertFalse(ReturnRequest.objects.exists())

    def test_unpaid_order_is_rejected(self):
        order = self.place((self.saree, 1))
        self.advance(self.seller, order, *DELIVERY_STEPS)

        response = self.request_return(self.item_of(order, self.saree))

        self.assertEqual(response.status_code, 409)
        self.assertIn("hasn't been paid", response.data["message"])

    def test_fully_refunded_order_is_rejected(self):
        self.assertEqual(self.refund(self.payment).status_code, 201)

        response = self.request_return()

        self.assertEqual(response.status_code, 409)
        self.assertIn("already been refunded", response.data["message"])

    @override_settings(RETURN_WINDOW_DAYS=3)
    def test_return_period_is_enforced(self):
        deliveries = OrderStatusHistory.objects.filter(order_item=self.item, new_status=OrderStatus.DELIVERED)
        deliveries.update(created_at=timezone.now() - timedelta(days=4))
        self.assertEqual(self.request_return().status_code, 409)

        deliveries.update(created_at=timezone.now() - timedelta(days=2))
        self.assertEqual(self.request_return().status_code, 201)

    def test_item_can_be_returned_once_until_the_request_is_cancelled(self):
        return_request = self.requested_return()
        self.assertEqual(self.request_return().status_code, 409)

        cancelled = self.post(self.customer, reverse("customer-returns:cancel", args=[return_request.id]))
        self.assertEqual(cancelled.data["data"]["return_request"]["status"], ReturnStatus.CANCELLED)
        self.assertEqual(self.request_return().status_code, 201)

    def test_rejected_return_is_final(self):
        self.admin_action(self.requested_return(), "reject", {"note": "Item was used."})

        self.assertEqual(self.request_return().status_code, 409)

    def test_another_customers_item_is_not_found(self):
        self.assertEqual(self.request_return(user=self.other_customer).status_code, 404)

    def test_input_is_validated(self):
        self.assertEqual(self.request_return(reason="BORED").status_code, 400)
        missing_details = self.request_return(reason="OTHER", details="")
        self.assertEqual(missing_details.status_code, 400)
        self.assertIn("details", missing_details.data["errors"])
        self.assertEqual(self.request_return(refund_amount="99999").status_code, 400)

    def test_order_return_options_explain_each_item(self):
        return_request = self.requested_return()
        url = reverse("customer-returns:order", args=[self.order.id])

        items = {row["order_item_id"]: row for row in self.get(self.customer, url).data["data"]["items"]}

        self.assertEqual(items[self.item.id]["return_request"]["id"], return_request.id)
        self.assertFalse(items[self.item.id]["can_return"])
        dupatta = items[self.item_of(self.order, self.dupatta).id]
        self.assertFalse(dupatta["can_return"])
        self.assertIn("delivered", dupatta["blocked_reason"])
        self.assertEqual(self.get(self.other_customer, url).status_code, 404)

    def test_database_allows_one_open_return_per_item(self):
        self.requested_return()

        with self.assertRaises(IntegrityError), transaction.atomic():
            ReturnRequest.objects.create(
                reference="RET-DUPLICATE",
                order_item=self.item,
                customer=self.customer,
                reason=ReturnReason.OTHER,
                refund_amount=Decimal("1.00"),
            )


class ReturnAccessTests(ReturnApiTestCase):

    def test_roles_only_reach_their_own_endpoints(self):
        for url, allowed in (
            (RETURNS_URL, self.customer),
            (SELLER_RETURNS_URL, self.seller),
            (ADMIN_RETURNS_URL, self.admin),
        ):
            for user in (self.customer, self.seller, self.admin):
                expected = 200 if user == allowed else 403
                self.assertEqual(self.get(user, url).status_code, expected, (url, user.role))
            self.client.credentials()
            self.assertEqual(self.client.get(url).status_code, 401)

    def test_customers_and_sellers_only_see_their_own_returns(self):
        return_request = self.requested_return()

        self.assertEqual(self.get(self.customer, RETURNS_URL).data["data"]["count"], 1)
        self.assertEqual(self.get(self.other_customer, RETURNS_URL).data["data"]["count"], 0)
        self.assertEqual(self.get(self.seller, SELLER_RETURNS_URL).data["data"]["count"], 1)
        self.assertEqual(self.get(self.other_seller, SELLER_RETURNS_URL).data["data"]["count"], 0)
        detail = reverse("customer-returns:detail", args=[return_request.id])
        self.assertEqual(self.get(self.other_customer, detail).status_code, 404)
        self.assertEqual(self.seller_action_on(return_request, "accept", seller=self.other_seller).status_code, 404)

    def test_seller_does_not_receive_customer_contact_details(self):
        return_request = self.requested_return()

        response = self.get(self.seller, reverse("returns:seller-detail", args=[return_request.id]))

        self.assertNotIn("customer", response.data["data"]["return_request"])
        self.assertNotIn(self.customer.email, str(response.data))

    def test_admin_filters_returns(self):
        return_request = self.requested_return()

        def count(**params):
            return self.get(self.admin, ADMIN_RETURNS_URL, params).data["data"]["count"]

        self.assertEqual(count(search=self.order.order_number), 1)
        self.assertEqual(count(search=return_request.reference), 1)
        self.assertEqual(count(search="nothing"), 0)
        self.assertEqual(count(status="APPROVED"), 0)
        self.assertEqual(count(shop=self.other_shop.id), 0)


class ReturnWorkflowTests(ReturnApiTestCase):

    def test_seller_responds_once_and_must_explain_an_objection(self):
        return_request = self.requested_return()
        self.assertEqual(self.seller_action_on(return_request, "reject").status_code, 400)

        response = self.seller_action_on(return_request, "reject", {"note": "It left us undamaged."})

        data = response.data["data"]["return_request"]
        self.assertEqual(data["status"], ReturnStatus.SELLER_REJECTED)
        self.assertEqual(data["actions"], [])
        self.assertEqual(self.seller_action_on(return_request, "accept").status_code, 409)
        self.assertEqual(self.admin_action(return_request, "approve").status_code, 200)

    def test_decisions_are_recorded_with_who_made_them(self):
        return_request = self.requested_return()
        self.seller_action_on(return_request, "accept", {"note": "Fine with us."})
        self.assertEqual(self.admin_action(return_request, "reject").status_code, 400)

        response = self.admin_action(return_request, "reject", {"note": "Item was used."})

        history = response.data["data"]["return_request"]["history"]
        self.assertEqual(
            [(entry["new_status"], entry["changed_by"]["role"], entry["note"]) for entry in history],
            [
                ("REQUESTED", "CUSTOMER", ""),
                ("SELLER_ACCEPTED", "SELLER", "Fine with us."),
                ("REJECTED", "ADMIN", "Item was used."),
            ],
        )
        self.assertEqual(self.refunds_sent, 0)

    def test_invalid_transitions_are_rejected(self):
        return_request = self.requested_return()
        self.assertEqual(self.admin_action(return_request, "complete", {"restock": True}).status_code, 409)
        self.assertEqual(self.admin_action(return_request, "refund").status_code, 409)

        self.admin_action(return_request, "reject", {"note": "Item was used."})

        self.assertEqual(self.admin_action(return_request, "approve").status_code, 409)
        cancel_url = reverse("customer-returns:cancel", args=[return_request.id])
        self.assertEqual(self.post(self.customer, cancel_url).status_code, 409)
        self.assertEqual(Refund.objects.count(), 0)

    def test_emails_follow_the_request(self):
        mail.outbox.clear()
        return_request = self.requested_return()
        self.assertEqual([message.to for message in mail.outbox], [[self.seller.email]])

        mail.outbox.clear()
        self.admin_action(return_request, "approve", {"note": "Use the original box."})
        self.assertCountEqual([message.to[0] for message in mail.outbox], [self.customer.email, self.seller.email])
        self.assertIn("Use the original box.", mail.outbox[0].body)


class ReturnRefundTests(ReturnApiTestCase):

    def complete(self, return_request, restock=True):
        return self.admin_action(return_request, "complete", {"restock": restock})

    def test_completed_return_refunds_the_item_and_restores_stock(self):
        return_request = self.approved_return()
        stock_before = self.stock()
        total_before = self.order.total_amount

        response = self.complete(return_request)

        self.assertEqual(response.status_code, 200, response.data)
        data = response.data["data"]["return_request"]
        self.assertEqual(data["status"], ReturnStatus.COMPLETED)
        self.assertEqual(
            data["refund"],
            {"status": "PROCESSED", "amount": str(self.item.item_total), "payment_id": self.payment.id},
        )
        self.assertEqual(data["actions"], [])
        self.assertEqual(Refund.objects.get().trigger, RefundTrigger.RETURN)
        self.assertEqual(self.stock(), stock_before + 2)
        movement = StockMovement.objects.get(movement_type=MovementType.ORDER_RESTORATION)
        self.assertEqual((movement.reason, movement.performed_by), ("Item returned", self.admin))
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, OrderPaymentStatus.PARTIALLY_REFUNDED)
        self.assertEqual(self.order.total_amount, total_before)

    def test_completing_twice_refunds_and_restocks_once(self):
        return_request = self.approved_return()
        self.complete(return_request)
        stock_after = self.stock()

        self.assertEqual(self.complete(return_request).status_code, 409)
        self.assertEqual(self.admin_action(return_request, "refund").status_code, 409)

        self.assertEqual(self.refunds_sent, 1)
        self.assertEqual(self.stock(), stock_after)

    def test_unsellable_item_is_refunded_without_restoring_stock(self):
        return_request = self.approved_return()
        stock_before = self.stock()
        self.assertEqual(self.admin_action(return_request, "complete").status_code, 400)

        response = self.complete(return_request, restock=False)

        self.assertFalse(response.data["data"]["return_request"]["is_restocked"])
        self.assertEqual(self.stock(), stock_before)
        self.assertEqual(self.refunds_sent, 1)

    def test_coupon_share_is_not_refunded(self):
        create_coupon()
        put_in_cart(self.customer, self.saree, 1)
        self.order = OrderPlacementService().place_order(self.customer, self.address.id, coupon_code="SAVE10")
        self.paid_payment(payment_id="pay_coupon")
        self.advance(self.seller, self.order, *DELIVERY_STEPS)
        self.item = self.item_of(self.order, self.saree)

        self.complete(self.approved_return())

        self.assertGreater(self.item.coupon_discount, 0)
        self.assertEqual(Refund.objects.get().amount, self.item.item_total - self.item.coupon_discount)

    def test_refund_never_exceeds_what_is_left_of_the_payment(self):
        return_request = self.approved_return()
        left = Decimal("100.00")
        self.refund(self.payment, str(self.payment.amount - left))

        self.complete(return_request)

        self.assertEqual(Refund.objects.get(trigger=RefundTrigger.RETURN).amount, left)

    def test_nothing_is_refunded_twice_after_a_manual_full_refund(self):
        return_request = self.approved_return()
        self.refund(self.payment)

        response = self.complete(return_request)

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["data"]["return_request"]["refund"])
        self.assertIn("nothing left to refund", response.data["message"])
        self.assertEqual(self.admin_action(return_request, "refund").status_code, 409)
        self.assertEqual(self.refunds_sent, 1)

    def test_rejected_refund_keeps_the_return_completed_and_can_be_retried(self):
        return_request = self.approved_return()
        self.razorpay.payment.refund.side_effect = BadRequestError("Insufficient balance")

        response = self.complete(return_request)

        data = response.data["data"]["return_request"]
        self.assertEqual((data["status"], data["refund"]["status"]), (ReturnStatus.COMPLETED, RefundStatus.FAILED))
        self.assertEqual(data["actions"], ["refund"])
        self.assertIn("failed", response.data["message"])

        self.razorpay.payment.refund.side_effect = self._gateway_refund
        retried = self.admin_action(return_request, "refund")
        self.assertEqual(retried.data["data"]["return_request"]["refund"]["status"], RefundStatus.PROCESSED)
        self.assertEqual(self.refunds_sent, 1)

    def test_retry_from_the_payment_updates_the_return_and_is_not_repeated(self):
        return_request = self.approved_return()
        self.razorpay.payment.refund.side_effect = BadRequestError("Insufficient balance")
        self.complete(return_request)
        failed = Refund.objects.get()
        self.razorpay.payment.refund.side_effect = self._gateway_refund
        retry_url = reverse("payments:admin-refund-retry", args=[failed.id])

        self.assertEqual(self.post(self.admin, retry_url).status_code, 201)
        self.assertEqual(self.post(self.admin, retry_url).status_code, 409)

        detail = self.get(self.admin, reverse("returns:admin-detail", args=[return_request.id]))
        self.assertEqual(detail.data["data"]["return_request"]["refund"]["status"], RefundStatus.PROCESSED)
        self.assertEqual(self.refunds_sent, 1)

    def test_unconfirmed_refund_is_not_sent_again(self):
        return_request = self.approved_return()
        self.razorpay.payment.refund.side_effect = requests.Timeout("slow")

        response = self.complete(return_request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["return_request"]["refund"]["status"], RefundStatus.PENDING)
        self.assertEqual(self.admin_action(return_request, "refund").status_code, 409)
        self.assertEqual(Refund.objects.count(), 1)

    @override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
    def test_return_stays_approved_when_payments_are_not_configured(self):
        return_request = self.approved_return()
        stock_before = self.stock()

        self.assertEqual(self.complete(return_request).status_code, 503)

        return_request.refresh_from_db()
        self.assertEqual(return_request.status, ReturnStatus.APPROVED)
        self.assertEqual(self.stock(), stock_before)

    def test_cancelling_another_item_still_refunds_only_that_item(self):
        self.complete(self.approved_return())
        dupatta = self.item_of(self.order, self.dupatta)

        self.post(self.customer, reverse("customer-orders:item-cancel", args=[self.order.id, dupatta.id]))

        refund = Refund.objects.get(trigger=RefundTrigger.CANCELLATION)
        self.assertEqual(refund.amount, dupatta.item_total)
