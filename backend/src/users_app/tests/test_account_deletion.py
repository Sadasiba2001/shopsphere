from unittest.mock import patch

from django.core import mail
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from razorpay.errors import BadRequestError, ServerError
from rest_framework_simplejwt.tokens import RefreshToken

from src.cart_app.models import Cart, CartItem
from src.cart_app.services.checkout_service import CheckoutService
from src.cart_app.tests.helpers import CART_URL, put_in_cart
from src.customers_app.models import Address
from src.inventory_app.models import Inventory, StockMovement
from src.orders_app.exceptions import OrderPartyUnavailable
from src.orders_app.models import Order, OrderStatus
from src.orders_app.services.order_placement_service import OrderPlacementService
from src.orders_app.tests.helpers import admin_order_url, order_url
from src.payments_app.models import Payment, PaymentStatus, PaymentTransaction, Refund, RefundStatus, TransactionSource
from src.payments_app.services.payment_settlement_service import PaymentSettlementService
from src.payments_app.tests.helpers import PaymentApiTestCase, payment_entity
from src.payments_app.tests.test_duplicate_payments import DuplicatePaymentTestCase, dashboard_refund
from src.products_app.tests.helpers import PRODUCTS_URL, my_product_url
from src.returns_app.models import ReturnReason, ReturnRequest, ReturnStatus
from src.reviews_app.models import ProductReview
from src.shops_app.models import Shop, ShopApprovalStatus
from src.shops_app.tests.helpers import ADMIN_LIST_URL as ADMIN_SHOPS_URL
from src.shops_app.tests.helpers import MY_SHOP_URL, admin_url, create_admin, create_seller, create_shop, set_status
from src.users_app.exceptions import AccountAlreadyDeleted
from src.users_app.models import AccountDeletion, AccountStatus, DeletionInitiator, User, UserAdminAction
from src.users_app.services.deletion.account_deletion_service import AccountDeletionService
from src.users_app.tests.helpers import STRONG_PASSWORD, create_user
from src.wishlist_app.models import WishlistItem

ME_URL = reverse("users:me")
OWN_DELETION_URL = reverse("users:me-deletion")
DELETIONS_URL = reverse("users:admin-deletions")
USERS_URL = reverse("users:admin-list")
LOGIN_URL = reverse("users:login")
REFRESH_URL = reverse("users:token-refresh")
REGISTER_URL = reverse("users:register-customer")
FORGOT_PASSWORD_URL = reverse("users:forgot-password")
DELIVERY_STEPS = ("confirm", "process", "ship", "deliver")
CONFIRMED_REQUEST = {"password": STRONG_PASSWORD, "confirmation": "DELETE"}
REASON = {"reason": "Requested by email."}
GST_NUMBER = "27AAPFU0939F1ZV"


def deletion_url(user_id):
    return reverse("users:admin-deletion", args=[user_id])


def processed_refund(razorpay_payment_id, data, **options):
    return {"id": f"rfnd_{data['receipt']}", "amount": data["amount"], "status": "processed"}


class AccountDeletionTestCase(PaymentApiTestCase):

    def delete_own(self, user, **overrides):
        self.authenticate(user)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(OWN_DELETION_URL, {**CONFIRMED_REQUEST, **overrides}, format="json")

    def delete_as_admin(self, user, admin=None, body=None):
        self.authenticate(admin or self.admin)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(deletion_url(user.id), REASON if body is None else body, format="json")

    def deliver(self):
        self.advance(self.seller, self.order, *DELIVERY_STEPS)

    def cancel_order(self):
        self.authenticate(self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(order_url(self.order.id, "cancel"))
        self.assertEqual(response.status_code, 200, response.data)

    def create_return(self, status, item=None):
        item = item or self.item_of(self.order, self.saree)
        return ReturnRequest.objects.create(
            reference=f"RET-{status}",
            order_item=item,
            customer=self.customer,
            reason=ReturnReason.DAMAGED,
            status=status,
            refund_amount=item.item_total,
        )

    def create_refund(self, payment, status, **fields):
        return Refund.objects.create(
            reference=f"REF-{status}",
            payment=payment,
            amount=payment.amount,
            status=status,
            reason="Refund",
            **fields,
        )

    def assert_deleted(self, response, user):
        self.assertEqual(response.status_code, 200, response.data)
        user.refresh_from_db()
        self.assertEqual(user.account_status, AccountStatus.DELETED)

    def assert_blocked(self, response, user, *codes):
        self.assertEqual(response.status_code, 409, response.data)
        self.assertEqual(set(response.data["errors"]), {code.lower() for code in codes})
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertFalse(AccountDeletion.objects.filter(user=user).exists())


class CustomerSelfDeletionTests(AccountDeletionTestCase):

    def test_customer_deletes_own_account(self):
        self.deliver()

        response = self.delete_own(self.customer, reason="Moving away")

        self.assert_deleted(response, self.customer)
        self.assertNotIn("data", response.data)
        self.assertNotIn("customer@example.com", self.customer.email)
        self.assertTrue(self.customer.email.endswith("@deleted.invalid"))
        self.assertEqual((self.customer.first_name, self.customer.last_name), ("Deleted user", ""))
        self.assertEqual(self.customer.phone, "")
        self.assertIsNone(self.customer.last_login)
        self.assertFalse(self.customer.has_usable_password())
        deletion = AccountDeletion.objects.get(user=self.customer)
        self.assertEqual(deletion.initiated_by, DeletionInitiator.SELF)
        self.assertEqual(deletion.performed_by, self.customer)
        self.assertEqual(deletion.reason, "Moving away")

    def test_password_and_confirmation_are_required(self):
        self.cancel_order()
        cases = (
            ({"password": "Wrong-Password-1!"}, "password"),
            ({"password": ""}, "password"),
            ({"confirmation": "yes"}, "confirmation"),
            ({"confirmation": ""}, "confirmation"),
        )
        for overrides, field in cases:
            with self.subTest(overrides=overrides):
                response = self.delete_own(self.customer, **overrides)

                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data["errors"])
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_active)

    def test_disposable_data_is_removed_without_touching_other_customers(self):
        self.cancel_order()
        for customer in (self.customer, self.other_customer):
            put_in_cart(customer, self.saree, 1)
            WishlistItem.objects.create(customer=customer, product=self.saree)
        other_email = self.other_customer.email

        self.assert_deleted(self.delete_own(self.customer), self.customer)

        for model in (Address, Cart, WishlistItem):
            with self.subTest(model=model.__name__):
                self.assertFalse(model.objects.filter(customer=self.customer).exists())
                self.assertEqual(model.objects.filter(customer=self.other_customer).count(), 1)
        self.assertEqual(CartItem.objects.count(), 1)
        self.other_customer.refresh_from_db()
        self.assertEqual(self.other_customer.email, other_email)
        self.assertTrue(self.other_customer.is_active)

    def test_orders_and_payments_stay_exactly_as_they_were(self):
        payment = self.paid_payment()
        self.deliver()
        Order.objects.filter(pk=self.order.pk).update(customer_notes="Call Asha on 98765")
        item = self.item_of(self.order, self.saree)
        before = (self.order.total_amount, item.product_name, item.product_sku, item.unit_price, item.item_total)
        transactions = PaymentTransaction.objects.count()
        movements = StockMovement.objects.count()
        delivery_address = self.order.delivery_address
        self.assertNotEqual(delivery_address["phone"], "")

        self.assert_deleted(self.delete_own(self.customer), self.customer)

        self.order.refresh_from_db()
        item.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(
            before,
            (self.order.total_amount, item.product_name, item.product_sku, item.unit_price, item.item_total),
        )
        self.assertEqual(self.order.status, OrderStatus.DELIVERED)
        self.assertEqual(self.order.customer, self.customer)
        self.assertEqual((payment.status, payment.razorpay_payment_id), (PaymentStatus.SUCCESS, "pay_test001"))
        self.assertEqual(PaymentTransaction.objects.count(), transactions)
        self.assertEqual(StockMovement.objects.count(), movements)
        self.assertEqual(self.order.delivery_address, delivery_address)
        self.assertEqual(self.order.customer_notes, "Call Asha on 98765")
        self.authenticate(self.admin)
        self.assertEqual(self.client.get(admin_order_url(self.order.id)).status_code, 200)

    def test_published_reviews_stay_anonymously_and_withdrawn_reviews_are_erased(self):
        self.cancel_order()
        published = ProductReview.objects.create(
            product=self.saree,
            customer=self.customer,
            rating=5,
            title="Lovely",
            comment="Great weave",
        )
        withdrawn = ProductReview.objects.create(
            product=self.dupatta,
            customer=self.customer,
            rating=2,
            comment="My phone is 98765",
            deleted_at=timezone.now(),
        )

        self.assert_deleted(self.delete_own(self.customer), self.customer)

        self.client.credentials()
        response = self.client.get(f"{PRODUCTS_URL}{self.saree.slug}/reviews/")
        self.assertContains(response, "Great weave")
        self.assertContains(response, "Deleted user")
        published.refresh_from_db()
        withdrawn.refresh_from_db()
        self.assertEqual(published.title, "Lovely")
        self.assertEqual(withdrawn.comment, "")

    def test_every_credential_stops_working(self):
        self.cancel_order()
        refresh = RefreshToken.for_user(self.customer)
        email = self.customer.email

        self.assert_deleted(self.delete_own(self.customer), self.customer)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
        for url in (ME_URL, CART_URL, OWN_DELETION_URL):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.post(OWN_DELETION_URL, CONFIRMED_REQUEST, format="json").status_code, 401)
        self.client.credentials()
        self.assertEqual(self.client.post(REFRESH_URL, {"refresh": str(refresh)}).status_code, 401)
        for login_email in (email, self.customer.email):
            login = self.client.post(LOGIN_URL, {"email": login_email, "password": STRONG_PASSWORD})
            self.assertEqual(login.status_code, 401)
        mail.outbox.clear()
        self.client.post(FORGOT_PASSWORD_URL, {"email": self.customer.email})
        self.assertEqual(mail.outbox, [])

    def test_email_can_be_registered_again_as_a_separate_account(self):
        self.cancel_order()
        email = self.customer.email
        self.delete_own(self.customer)

        self.client.credentials()
        response = self.client.post(
            REGISTER_URL,
            {"email": email, "password": STRONG_PASSWORD, "first_name": "Asha"},
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertFalse(Order.objects.filter(customer_id=response.data["data"]["user"]["id"]).exists())

    def test_self_service_cannot_target_another_account(self):
        self.cancel_order()

        response = self.delete_own(self.customer, user_id=self.other_customer.id)

        self.assertEqual(response.status_code, 400)
        self.assertIn("user_id", response.data["errors"])
        self.assertEqual(self.delete_own(self.customer).status_code, 200)
        self.other_customer.refresh_from_db()
        self.assertTrue(self.other_customer.is_active)

    def test_duplicate_requests_conflict(self):
        self.cancel_order()
        concurrent_request_user = User.objects.get(pk=self.customer.pk)
        self.delete_own(self.customer)

        response = self.delete_as_admin(self.customer)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["message"], "This account has already been deleted.")
        with self.assertRaises(AccountAlreadyDeleted):
            AccountDeletionService().delete_own_account(concurrent_request_user, STRONG_PASSWORD)
        self.assertEqual(AccountDeletion.objects.count(), 1)

    def test_eligibility_lists_blockers(self):
        self.authenticate(self.customer)
        eligibility = self.client.get(OWN_DELETION_URL).data["data"]["eligibility"]
        self.assertFalse(eligibility["can_delete"])
        self.assertEqual([(entry["code"], entry["count"]) for entry in eligibility["blockers"]], [("ACTIVE_ORDERS", 1)])

        self.cancel_order()
        eligibility = self.client.get(OWN_DELETION_URL).data["data"]["eligibility"]
        self.assertEqual(eligibility, {"can_delete": True, "blockers": []})

    def test_requires_authentication(self):
        self.client.credentials()

        self.assertEqual(self.client.get(OWN_DELETION_URL).status_code, 401)
        self.assertEqual(self.client.post(OWN_DELETION_URL, CONFIRMED_REQUEST, format="json").status_code, 401)


class CustomerDeletionBlockerTests(AccountDeletionTestCase):

    def test_every_order_in_progress_blocks(self):
        self.assert_blocked(self.delete_own(self.customer), self.customer, "ACTIVE_ORDERS")
        for step in DELIVERY_STEPS[:-1]:
            self.advance(self.seller, self.order, step)
            with self.subTest(step=step):
                self.assert_blocked(self.delete_own(self.customer), self.customer, "ACTIVE_ORDERS")

    def test_payment_being_processed_blocks(self):
        payment = self.pending_payment()
        self.deliver()
        Payment.objects.filter(pk=payment.pk).update(status=PaymentStatus.PROCESSING)

        self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_PAYMENTS")

    def test_abandoned_checkout_of_a_cancelled_order_does_not_block(self):
        payment = self.pending_payment()
        self.cancel_order()

        self.assert_deleted(self.delete_own(self.customer), self.customer)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PENDING)

    def test_pending_refund_blocks_until_it_is_processed(self):
        payment = self.paid_payment()
        self.deliver()
        refund = self.create_refund(payment, RefundStatus.PENDING)
        self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_REFUNDS")

        Refund.objects.filter(pk=refund.pk).update(status=RefundStatus.PROCESSED)
        self.assert_deleted(self.delete_own(self.customer), self.customer)

    def test_failed_cancellation_refund_that_is_still_owed_blocks(self):
        self.paid_payment()
        self.razorpay.payment.refund.side_effect = BadRequestError("rejected")
        self.cancel_order()
        self.assertEqual(Refund.objects.get().status, RefundStatus.FAILED)

        self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_REFUNDS")

    def test_completed_cancellation_refund_does_not_block(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.side_effect = processed_refund
        self.cancel_order()
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)

        self.assert_deleted(self.delete_own(self.customer), self.customer)
        self.assertEqual(Refund.objects.get().amount, payment.amount)

    def test_partly_cancelled_order_blocks_only_while_its_refund_is_owed(self):
        order = self.place((self.saree, 1), (self.dupatta, 1))
        payment = self.paid_payment(order)
        self.cancel_order()
        self.razorpay.payment.refund.side_effect = BadRequestError("rejected")
        self.authenticate(self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(order_url(order.id) + f"items/{self.item_of(order, self.dupatta).id}/cancel/")
        self.advance(self.seller, order, *DELIVERY_STEPS)
        self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_REFUNDS")

        failed = Refund.objects.get(payment=payment)
        Refund.objects.filter(pk=failed.pk).update(status=RefundStatus.PROCESSED)
        self.assert_deleted(self.delete_own(self.customer), self.customer)

    def test_unresolved_returns_block(self):
        payment = self.paid_payment()
        self.deliver()
        return_request = self.create_return(ReturnStatus.REQUESTED)
        for status in (
            ReturnStatus.REQUESTED,
            ReturnStatus.SELLER_ACCEPTED,
            ReturnStatus.SELLER_REJECTED,
            ReturnStatus.APPROVED,
            ReturnStatus.COMPLETED,
        ):
            ReturnRequest.objects.filter(pk=return_request.pk).update(status=status)
            with self.subTest(status=status):
                self.assert_blocked(self.delete_own(self.customer), self.customer, "OPEN_RETURNS")

        self.create_refund(payment, RefundStatus.PROCESSED, source_reference=return_request.reference)
        self.assert_deleted(self.delete_own(self.customer), self.customer)
        self.assertTrue(ReturnRequest.objects.filter(pk=return_request.pk).exists())

    def test_rejected_return_does_not_block(self):
        self.paid_payment()
        self.deliver()
        self.create_return(ReturnStatus.REJECTED)

        self.assert_deleted(self.delete_own(self.customer), self.customer)

    def test_late_capture_is_refunded_without_emailing_the_deleted_customer(self):
        payment = self.pending_payment()
        self.cancel_order()
        self.assert_deleted(self.delete_own(self.customer), self.customer)
        self.razorpay.payment.refund.side_effect = processed_refund
        mail.outbox.clear()

        with self.captureOnCommitCallbacks(execute=True):
            PaymentSettlementService().apply_gateway_payment(
                payment,
                payment_entity(payment),
                TransactionSource.WEBHOOK,
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.REFUNDED)
        self.assertEqual(mail.outbox, [])


class SellerSelfDeletionTests(AccountDeletionTestCase):

    def test_seller_deletion_closes_the_shop_and_keeps_history(self):
        payment = self.paid_payment()
        self.deliver()
        put_in_cart(self.other_customer, self.saree, 1)
        item = self.item_of(self.order, self.saree)
        quantity = Inventory.objects.get(product=self.saree).available_quantity
        movements = StockMovement.objects.count()
        token = RefreshToken.for_user(self.seller).access_token
        shop_fields = ("business_email", "business_phone", "address", "city", "postal_code", "description")
        shop_details = {field: getattr(self.shop, field) for field in shop_fields}

        self.assert_deleted(self.delete_own(self.seller), self.seller)

        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, ShopApprovalStatus.CLOSED)
        self.assertEqual((self.shop.owner, self.shop.name), (self.seller, "Asha Handlooms"))
        self.assertEqual({field: getattr(self.shop, field) for field in shop_fields}, shop_details)
        self.saree.refresh_from_db()
        self.assertTrue(self.saree.is_archived)
        self.assertFalse(self.saree.is_active)
        item.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual((item.product, item.shop, item.shop_name), (self.saree, self.shop, "Asha Handlooms"))
        self.assertEqual(payment.status, PaymentStatus.SUCCESS)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, quantity)
        self.assertEqual(StockMovement.objects.count(), movements)
        self.assertEqual(CartItem.objects.filter(cart__customer=self.other_customer).count(), 1)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        for url in (MY_SHOP_URL, my_product_url(self.saree.id), reverse("orders:seller-list")):
            self.assertEqual(self.client.get(url).status_code, 401)

    def test_other_shops_keep_selling(self):
        self.cancel_order()

        self.assert_deleted(self.delete_own(self.seller), self.seller)

        self.client.credentials()
        products = self.client.get(PRODUCTS_URL).data["data"]["results"]
        self.assertEqual([product["id"] for product in products], [self.dupatta.id])
        self.other_shop.refresh_from_db()
        self.assertEqual(self.other_shop.approval_status, ShopApprovalStatus.APPROVED)
        self.assertNotEqual(self.other_shop.business_email, "")

    def test_customer_still_sees_the_order_after_the_seller_is_gone(self):
        self.deliver()
        self.assert_deleted(self.delete_own(self.seller), self.seller)

        self.authenticate(self.customer)
        response = self.client.get(order_url(self.order.id))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.saree.name)
        self.assertContains(response, "Asha Handlooms")

    def test_active_orders_block(self):
        self.assert_blocked(self.delete_own(self.seller), self.seller, "ACTIVE_ORDERS")

        self.shop.refresh_from_db()
        self.saree.refresh_from_db()
        self.assertEqual(self.shop.approval_status, ShopApprovalStatus.APPROVED)
        self.assertTrue(self.saree.is_active)

    def test_orders_of_other_shops_do_not_block(self):
        self.cancel_order()
        self.place((self.dupatta, 1))

        self.assert_deleted(self.delete_own(self.seller), self.seller)

    def test_outstanding_refunds_payments_and_returns_block(self):
        payment = self.paid_payment()
        self.deliver()
        refund = self.create_refund(payment, RefundStatus.PENDING)
        return_request = self.create_return(ReturnStatus.REQUESTED)
        self.assert_blocked(self.delete_own(self.seller), self.seller, "PENDING_REFUNDS", "OPEN_RETURNS")

        Refund.objects.filter(pk=refund.pk).update(status=RefundStatus.PROCESSED)
        ReturnRequest.objects.filter(pk=return_request.pk).update(status=ReturnStatus.REJECTED)
        Payment.objects.filter(pk=payment.pk).update(status=PaymentStatus.PROCESSING)
        self.assert_blocked(self.delete_own(self.seller), self.seller, "PENDING_PAYMENTS")

    def test_another_shops_return_does_not_block(self):
        order = self.place((self.dupatta, 1))
        self.cancel_order()
        self.advance(self.other_seller, order, *DELIVERY_STEPS)
        self.create_return(ReturnStatus.REQUESTED, item=self.item_of(order, self.dupatta))

        self.assert_deleted(self.delete_own(self.seller), self.seller)
        self.assert_blocked(self.delete_own(self.other_seller), self.other_seller, "OPEN_RETURNS")

    def test_suspended_shop_needs_an_administrator(self):
        self.cancel_order()
        set_status(self.shop, ShopApprovalStatus.SUSPENDED)
        self.assert_blocked(self.delete_own(self.seller), self.seller, "SHOP_SUSPENDED")

        self.assert_deleted(self.delete_as_admin(self.seller), self.seller)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, ShopApprovalStatus.CLOSED)

    def test_sellers_without_an_approved_shop_can_be_deleted(self):
        for status in (ShopApprovalStatus.DRAFT, ShopApprovalStatus.PENDING, ShopApprovalStatus.REJECTED, None):
            seller = create_seller(email=f"{status}@example.com")
            if status:
                create_shop(seller, status)
            with self.subTest(status=status):
                self.assert_deleted(self.delete_own(seller), seller)

    def test_gst_number_can_be_used_by_a_new_shop(self):
        self.cancel_order()
        Shop.objects.filter(pk=self.shop.pk).update(gst_number=GST_NUMBER)
        self.delete_own(self.seller)

        self.authenticate(create_seller(email="returning@example.com"))
        response = self.client.post(
            reverse("shops:create"),
            {"name": "Asha Again", "gst_number": GST_NUMBER},
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.gst_number, GST_NUMBER)
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_shop(create_seller(email="third@example.com"), gst_number=GST_NUMBER)

    def test_closed_shop_is_hidden_and_cannot_be_reopened(self):
        self.cancel_order()
        self.delete_own(self.seller)
        self.authenticate(self.admin)

        for action, body in (("approve", {}), ("reject", REASON), ("suspend", REASON), ("reactivate", {})):
            with self.subTest(action=action):
                response = self.client.post(admin_url(self.shop.id, action), body, format="json")
                self.assertEqual(response.status_code, 409)
        shops = self.client.get(ADMIN_SHOPS_URL).data["data"]["results"]
        self.assertNotIn(self.shop.id, [shop["id"] for shop in shops])
        closed = self.client.get(ADMIN_SHOPS_URL, {"status": "CLOSED"}).data["data"]["results"]
        self.assertEqual([shop["id"] for shop in closed], [self.shop.id])


class ReturnsAfterSellerDeletionTests(AccountDeletionTestCase):

    def setUp(self):
        super().setUp()
        self.payment = self.paid_payment()
        self.deliver()
        self.assert_deleted(self.delete_own(self.seller), self.seller)
        self.razorpay.payment.refund.side_effect = processed_refund

    def request_return(self):
        self.authenticate(self.customer)
        item = self.item_of(self.order, self.saree)
        body = {"order_item_id": item.id, "reason": ReturnReason.DAMAGED, "details": "Torn border"}
        response = self.client.post(reverse("customer-returns:collection"), body, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return ReturnRequest.objects.get()

    def admin_return_action(self, return_request, action, **body):
        self.authenticate(self.admin)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse(f"returns:admin-{action}", args=[return_request.id]), body, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        return_request.refresh_from_db()

    def test_admin_approves_completes_and_refunds_without_the_seller(self):
        mail.outbox.clear()
        return_request = self.request_return()
        quantity = Inventory.objects.get(product=self.saree).available_quantity

        self.admin_return_action(return_request, "approve")
        self.admin_return_action(return_request, "complete", restock=True)

        self.payment.refresh_from_db()
        self.assertEqual(return_request.status, ReturnStatus.COMPLETED)
        self.assertEqual(return_request.details, "Torn border")
        self.assertEqual(self.payment.status, PaymentStatus.REFUNDED)
        self.assertGreater(Inventory.objects.get(product=self.saree).available_quantity, quantity)
        self.seller.refresh_from_db()
        self.assertNotIn(self.seller.email, [address for message in mail.outbox for address in message.to])

    def test_admin_rejects_without_the_seller(self):
        return_request = self.request_return()

        self.admin_return_action(return_request, "reject", note="Outside the policy")

        self.assertEqual(return_request.status, ReturnStatus.REJECTED)
        self.razorpay.payment.refund.assert_not_called()


class PaymentVerificationTests(AccountDeletionTestCase, DuplicatePaymentTestCase):

    def test_refunded_duplicate_stops_blocking_customer_and_seller(self):
        _, duplicate = self.duplicate_payment()
        self.deliver()
        self.gateway_reports(duplicate, status="captured")
        for user in (self.customer, self.seller):
            self.assert_blocked(self.delete_own(user), user, "PENDING_PAYMENTS")

        self.gateway_reports(duplicate, dashboard_refund(duplicate))
        self.assert_deleted(self.delete_own(self.customer), self.customer)
        self.assert_deleted(self.delete_as_admin(self.seller), self.seller)
        duplicate.refresh_from_db()
        self.assertEqual(duplicate.status, PaymentStatus.REFUNDED)

    def test_eligibility_uses_the_verified_state(self):
        _, duplicate = self.duplicate_payment()
        self.deliver()
        self.gateway_reports(duplicate, dashboard_refund(duplicate))
        self.authenticate(self.customer)

        response = self.client.get(OWN_DELETION_URL)

        self.assertTrue(response.data["data"]["eligibility"]["can_delete"], response.data)

    def test_unverifiable_payment_keeps_blocking(self):
        _, duplicate = self.duplicate_payment()
        self.deliver()
        self.razorpay.order.payments.side_effect = ServerError("unavailable")
        self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_PAYMENTS")

        with self.settings(RAZORPAY_TEST_MODE_ENABLED=False):
            self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_PAYMENTS")
        duplicate.refresh_from_db()
        self.assertEqual(duplicate.status, PaymentStatus.PROCESSING)

    def test_owed_refund_completed_in_the_dashboard_stops_blocking(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.side_effect = BadRequestError("rejected")
        self.cancel_order()
        self.assert_blocked(self.delete_own(self.customer), self.customer, "PENDING_REFUNDS")

        self.gateway_reports(payment, dashboard_refund(payment))
        self.assert_deleted(self.delete_own(self.customer), self.customer)

    def test_returned_item_refunded_in_the_dashboard_stops_blocking(self):
        payment = self.paid_payment()
        self.deliver()
        self.create_return(ReturnStatus.COMPLETED)
        self.assert_blocked(self.delete_own(self.seller), self.seller, "OPEN_RETURNS")

        self.gateway_reports(payment, dashboard_refund(payment))
        self.assert_deleted(self.delete_own(self.seller), self.seller)

    def test_gateway_is_not_called_when_it_cannot_change_the_answer(self):
        self.pending_payment()
        self.assert_blocked(self.delete_own(self.customer), self.customer, "ACTIVE_ORDERS", "PENDING_PAYMENTS")
        self.cancel_order()
        self.assert_deleted(self.delete_own(self.customer), self.customer)

        self.razorpay.order.payments.assert_not_called()
        self.razorpay.payment.fetch_multiple_refund.assert_not_called()


class OrderPlacedDuringDeletionTests(AccountDeletionTestCase):

    def assert_order_rejected_when_deleted_during_checkout(self, user):
        put_in_cart(self.other_customer, self.saree, 1)
        original_preview = CheckoutService.preview

        def preview_then_delete(service, *args, **kwargs):
            checkout = original_preview(service, *args, **kwargs)
            User.objects.filter(pk=user.pk).update(is_active=False, deleted_at=timezone.now())
            return checkout

        stock = Inventory.objects.get(product=self.saree).available_quantity
        orders = Order.objects.count()
        with patch.object(CheckoutService, "preview", preview_then_delete), self.assertRaises(OrderPartyUnavailable):
            OrderPlacementService().place_order(self.other_customer, self.other_address.id)
        self.assertEqual(Order.objects.count(), orders)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, stock)

    def test_order_is_rejected_when_the_seller_was_just_deleted(self):
        self.assert_order_rejected_when_deleted_during_checkout(self.seller)

    def test_order_is_rejected_when_the_customer_was_just_deleted(self):
        self.assert_order_rejected_when_deleted_during_checkout(self.other_customer)


class AdminDeletionTests(AccountDeletionTestCase):

    def test_admin_deletes_customer_and_seller(self):
        self.deliver()
        for user in (self.customer, self.seller):
            with self.subTest(role=user.role):
                response = self.delete_as_admin(user)

                self.assert_deleted(response, user)
                deletion = AccountDeletion.objects.get(user=user)
                self.assertEqual(deletion.initiated_by, DeletionInitiator.ADMIN)
                self.assertEqual((deletion.performed_by, deletion.reason), (self.admin, REASON["reason"]))
                body = response.data["data"]["deletion"]
                self.assertEqual(body["performed_by"]["id"], self.admin.id)
                self.assertEqual(body["user"], {"id": user.id, "role": user.role})

    def test_admin_is_held_to_the_same_blockers(self):
        self.assert_blocked(self.delete_as_admin(self.customer), self.customer, "ACTIVE_ORDERS")
        self.assert_blocked(self.delete_as_admin(self.seller), self.seller, "ACTIVE_ORDERS")

    def test_admin_can_delete_suspended_and_deactivated_accounts(self):
        for action in ("suspend", "deactivate"):
            user = create_user(email=f"{action}@example.com")
            self.authenticate(self.admin)
            self.client.post(reverse(f"users:admin-{action}", args=[user.id]), REASON, format="json")
            with self.subTest(action=action):
                self.assert_deleted(self.delete_as_admin(user), user)
                self.assertEqual(UserAdminAction.objects.filter(user=user).count(), 1)

    def test_reason_is_required(self):
        for body in ({}, {"reason": " "}, {**REASON, "force": True}):
            with self.subTest(body=body):
                self.assertEqual(self.delete_as_admin(self.other_customer, body=body).status_code, 400)
        self.other_customer.refresh_from_db()
        self.assertTrue(self.other_customer.is_active)

    def test_only_admins_reach_the_admin_endpoints(self):
        for user in (self.customer, self.seller):
            with self.subTest(role=user.role):
                self.assertEqual(self.delete_as_admin(self.other_customer, admin=user).status_code, 403)
                self.assertEqual(self.client.get(deletion_url(self.other_customer.id)).status_code, 403)
                self.assertEqual(self.client.get(DELETIONS_URL).status_code, 403)
        self.client.credentials()
        for url in (deletion_url(self.other_customer.id), DELETIONS_URL):
            self.assertEqual(self.client.get(url).status_code, 401)
        self.other_customer.refresh_from_db()
        self.assertTrue(self.other_customer.is_active)

    def test_last_administrator_cannot_be_deleted(self):
        self.assertEqual(User.objects.filter(role=User.Role.ADMIN, is_active=True).count(), 1)

        self.assertEqual(self.delete_as_admin(self.admin).status_code, 403)
        self.assertEqual(self.delete_own(self.admin).status_code, 403)

        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_staff_and_superuser_accounts_are_protected(self):
        ordinary_admin = create_user(email="ordinary@example.com", role=User.Role.ADMIN, is_staff=True)
        superuser = create_admin(email="super@example.com")
        staff = create_user(email="staff@example.com", is_staff=True)
        superuser_customer = create_user(email="odd@example.com", is_superuser=True)

        for actor, target in (
            (ordinary_admin, superuser),
            (superuser, ordinary_admin),
            (superuser, staff),
            (ordinary_admin, superuser_customer),
        ):
            with self.subTest(actor=actor.email, target=target.email):
                self.assertEqual(self.delete_as_admin(target, admin=actor).status_code, 403)
                target.refresh_from_db()
                self.assertTrue(target.is_active)
        self.assertEqual(self.delete_own(staff).status_code, 403)

    def test_unknown_user_returns_not_found(self):
        self.authenticate(self.admin)

        self.assertEqual(self.client.get(deletion_url(99999)).status_code, 404)
        self.assertEqual(self.client.post(deletion_url(99999), REASON, format="json").status_code, 404)

    def test_eligibility_before_and_after_deletion(self):
        self.authenticate(self.admin)
        blocked = self.client.get(deletion_url(self.customer.id)).data["data"]["eligibility"]
        self.assertFalse(blocked["can_delete"])
        self.assertEqual([entry["code"] for entry in blocked["blockers"]], ["ACTIVE_ORDERS"])
        self.assertIsNone(blocked["deletion"])
        protected = self.client.get(deletion_url(self.admin.id)).data["data"]["eligibility"]
        self.assertEqual([entry["code"] for entry in protected["blockers"]], ["ADMIN_ACCOUNT"])

        self.delete_as_admin(self.other_customer)
        deleted = self.client.get(deletion_url(self.other_customer.id)).data["data"]["eligibility"]
        self.assertEqual([entry["code"] for entry in deleted["blockers"]], ["ALREADY_DELETED"])
        self.assertEqual(deleted["user"]["account_status"], AccountStatus.DELETED)
        self.assertEqual(deleted["deletion"]["reason"], REASON["reason"])

    def test_deleted_account_cannot_be_reactivated(self):
        self.delete_as_admin(self.other_customer)

        for action in ("reactivate", "suspend", "deactivate"):
            with self.subTest(action=action):
                url = reverse(f"users:admin-{action}", args=[self.other_customer.id])
                self.assertEqual(self.client.post(url, REASON, format="json").status_code, 409)

    def test_history_lists_and_filters_deletions(self):
        self.deliver()
        self.delete_own(self.customer)
        self.delete_as_admin(self.seller)

        def listed(**params):
            response = self.client.get(DELETIONS_URL, params)
            self.assertEqual(response.status_code, 200)
            return [entry["user"]["id"] for entry in response.data["data"]["results"]]

        self.assertEqual(listed(), [self.seller.id, self.customer.id])
        self.assertEqual(listed(role="CUSTOMER"), [self.customer.id])
        self.assertEqual(listed(initiated_by="ADMIN"), [self.seller.id])
        self.assertEqual(self.client.get(DELETIONS_URL, {"initiated_by": "NOBODY"}).status_code, 400)

    def test_user_list_hides_deleted_accounts_unless_asked(self):
        self.delete_as_admin(self.other_customer)

        def listed(**params):
            return [user["id"] for user in self.client.get(USERS_URL, params).data["data"]["results"]]

        self.assertNotIn(self.other_customer.id, listed())
        self.assertNotIn(self.other_customer.id, listed(status="DEACTIVATED"))
        self.assertEqual(listed(status="DELETED"), [self.other_customer.id])


class DeletionIntegrityTests(AccountDeletionTestCase):

    def test_failure_rolls_everything_back(self):
        self.deliver()
        put_in_cart(self.customer, self.saree, 1)
        WishlistItem.objects.create(customer=self.customer, product=self.saree)
        address = self.order.delivery_address
        emails = {user.pk: user.email for user in (self.customer, self.seller)}
        record = "src.users_app.repositories.account_deletion_repository.AccountDeletionRepository.record"

        for user in (self.customer, self.seller):
            with patch(record, side_effect=IntegrityError("boom")) as failing_step:
                with self.assertRaises(IntegrityError):
                    AccountDeletionService().delete_account(user.id, self.admin, REASON["reason"])
                failing_step.assert_called_once()

        for user in (self.customer, self.seller):
            user.refresh_from_db()
            self.assertEqual((user.email, user.is_active, user.deleted_at), (emails[user.pk], True, None))
            self.assertTrue(user.check_password(STRONG_PASSWORD))
        self.shop.refresh_from_db()
        self.saree.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.shop.approval_status, ShopApprovalStatus.APPROVED)
        self.assertNotEqual(self.shop.business_email, "")
        self.assertFalse(self.saree.is_archived)
        self.assertEqual(self.order.delivery_address, address)
        for model in (Address, Cart, WishlistItem):
            self.assertTrue(model.objects.filter(customer=self.customer).exists())
        self.assertFalse(AccountDeletion.objects.exists())

    def test_deletion_is_logged_without_personal_data(self):
        email = self.other_customer.email
        with self.assertLogs("src.users_app.services.deletion.account_deletion_service", "INFO") as logs:
            self.delete_as_admin(self.other_customer)

        self.assertIn(f"Account {self.other_customer.id} was deleted by user {self.admin.id} (ADMIN)", logs.output[0])
        self.assertNotIn(email, logs.output[0])

    def test_database_enforces_deletion_rules(self):
        own_deletion = {
            "user": self.customer,
            "initiated_by": DeletionInitiator.SELF,
            "performed_by": self.customer,
        }
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.filter(pk=self.customer.pk).update(deleted_at=timezone.now())
        with self.assertRaises(IntegrityError), transaction.atomic():
            AccountDeletion.objects.create(**{**own_deletion, "initiated_by": DeletionInitiator.ADMIN})
        AccountDeletion.objects.create(**own_deletion)
        with self.assertRaises(IntegrityError), transaction.atomic():
            AccountDeletion.objects.create(**own_deletion)
