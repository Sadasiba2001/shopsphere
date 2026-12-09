from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from rest_framework import status

from src.shops_app.exceptions import OnlySellersCanOwnShops, ShopNotApproved
from src.shops_app.models import Shop
from src.shops_app.services.shop_service import ShopService
from src.shops_app.tests.helpers import (
    ADMIN_LIST_URL,
    CREATE_URL,
    MY_SHOP_URL,
    RESUBMIT_URL,
    SUBMIT_URL,
    ShopApiTestCase,
    admin_url,
    create_seller,
    create_shop,
    set_status,
)
from src.users_app.models import User
from src.users_app.tests.helpers import create_user


class ShopEndpointAuthorizationTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller, Shop.ApprovalStatus.PENDING)

    def request(self, method, url):
        payload = {"reason": "Not allowed"} if url.endswith(("reject/", "suspend/")) else {}
        return getattr(self.client, method)(url, payload, format="json")

    def seller_endpoints(self):
        return [("post", CREATE_URL), ("get", MY_SHOP_URL), ("patch", MY_SHOP_URL), ("post", SUBMIT_URL), ("post", RESUBMIT_URL)]

    def admin_endpoints(self):
        return [("get", ADMIN_LIST_URL), ("get", admin_url(self.shop.id))] + [
            ("post", admin_url(self.shop.id, action)) for action in ("approve", "reject", "suspend", "reactivate")
        ]

    def test_anonymous_user_is_unauthenticated_everywhere(self):
        for method, url in self.seller_endpoints() + self.admin_endpoints():
            with self.subTest(method=method, url=url):
                self.assertEqual(self.request(method, url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_customer_is_forbidden_everywhere(self):
        self.authenticate(self.customer)
        for method, url in self.seller_endpoints() + self.admin_endpoints():
            with self.subTest(method=method, url=url):
                self.assertEqual(self.request(method, url).status_code, status.HTTP_403_FORBIDDEN)

    def test_seller_is_forbidden_on_admin_endpoints(self):
        self.authenticate(self.seller)
        for method, url in self.admin_endpoints():
            with self.subTest(method=method, url=url):
                self.assertEqual(self.request(method, url).status_code, status.HTTP_403_FORBIDDEN)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, Shop.ApprovalStatus.PENDING)

    def test_seller_cannot_approve_own_shop(self):
        self.authenticate(self.seller)

        response = self.client.post(admin_url(self.shop.id, "approve"), {"approval_status": "APPROVED"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, Shop.ApprovalStatus.PENDING)
        self.assertIsNone(self.shop.reviewed_by)

    def test_admin_is_forbidden_on_seller_endpoints(self):
        self.authenticate(self.admin)
        for method, url in self.seller_endpoints():
            with self.subTest(method=method, url=url):
                self.assertEqual(self.request(method, url).status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_flag_alone_does_not_grant_admin_access(self):
        staff_customer = create_user(email="staff.customer@example.com", is_staff=True)
        self.authenticate(staff_customer)

        response = self.client.post(admin_url(self.shop.id, "approve"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ShopSellingEligibilityTests(TestCase):

    def setUp(self):
        self.seller = create_seller()
        self.service = ShopService()

    def test_only_approved_shop_can_sell(self):
        expectations = {
            Shop.ApprovalStatus.DRAFT: False,
            Shop.ApprovalStatus.PENDING: False,
            Shop.ApprovalStatus.APPROVED: True,
            Shop.ApprovalStatus.REJECTED: False,
            Shop.ApprovalStatus.SUSPENDED: False,
        }
        shop = create_shop(self.seller)
        for approval_status, can_sell in expectations.items():
            with self.subTest(approval_status=approval_status):
                set_status(shop, approval_status)
                if can_sell:
                    self.assertEqual(self.service.get_sellable_shop(self.seller).pk, shop.pk)
                else:
                    with self.assertRaises(ShopNotApproved):
                        self.service.get_sellable_shop(self.seller)

    def test_seller_without_shop_cannot_sell(self):
        with self.assertRaises(ShopNotApproved):
            self.service.get_sellable_shop(self.seller)

    def test_service_refuses_non_seller_owner(self):
        customer = create_user(email="customer@example.com")

        with self.assertRaises(OnlySellersCanOwnShops):
            self.service.create_shop(customer, {"name": "Not Allowed"})

        self.assertFalse(Shop.objects.exists())


class ShopDatabaseConstraintTests(TestCase):

    def test_one_shop_per_owner_is_enforced_by_database(self):
        seller = create_seller()
        create_shop(seller)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Shop.objects.create(owner=seller, name="Second", slug="second")

    def test_rejected_shop_requires_reason_in_database(self):
        shop = create_shop(create_seller())

        with self.assertRaises(IntegrityError), transaction.atomic():
            Shop.objects.filter(pk=shop.pk).update(approval_status=Shop.ApprovalStatus.REJECTED, rejection_reason="")

    def test_suspended_shop_requires_reason_in_database(self):
        shop = create_shop(create_seller(), Shop.ApprovalStatus.APPROVED)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Shop.objects.filter(pk=shop.pk).update(approval_status=Shop.ApprovalStatus.SUSPENDED)

    def test_slug_is_not_editable_through_model_forms(self):
        self.assertFalse(Shop._meta.get_field("slug").editable)

    def test_invalid_status_value_is_rejected_by_database(self):
        shop = create_shop(create_seller())

        with self.assertRaises(IntegrityError), transaction.atomic():
            Shop.objects.filter(pk=shop.pk).update(approval_status="OPEN")

    def test_owner_deletion_is_protected(self):
        seller = create_seller()
        create_shop(seller)

        with self.assertRaises(ProtectedError):
            User.objects.filter(pk=seller.pk).delete()
