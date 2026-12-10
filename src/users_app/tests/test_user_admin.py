from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from src.products_app.tests.helpers import PRODUCTS_URL, create_category, create_product
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_admin, create_seller, create_shop
from src.users_app.models import AccountAction, AccountStatus, User, UserAdminAction
from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase, create_user

LIST_URL = reverse("users:admin-list")
ME_URL = reverse("users:me")
LOGIN_URL = reverse("users:login")
REFRESH_URL = reverse("users:token-refresh")
REASON = {"reason": "Repeated policy violations."}


def user_url(user_id, action=None):
    if action is None:
        return reverse("users:admin-detail", args=[user_id])
    return reverse(f"users:admin-{action}", args=[user_id])


class UserAdminTestCase(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.admin = create_admin()
        self.customer = create_user(email="customer@example.com", first_name="Asha", last_name="Rao")
        self.seller = create_seller()
        self.authenticate(self.admin)

    def act(self, user, action, data=None):
        return self.client.post(user_url(user.id, action), REASON if data is None else data, format="json")


class AdminUserListTests(UserAdminTestCase):

    def emails(self, **params):
        response = self.client.get(LIST_URL, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return [user["email"] for user in response.data["data"]["results"]]

    def test_lists_all_users_newest_first_without_password(self):
        response = self.client.get(LIST_URL)

        self.assertEqual(response.data["data"]["count"], 3)
        self.assertEqual(response.data["data"]["results"][0]["email"], self.seller.email)
        self.assertNotIn("password", response.data["data"]["results"][0])

    def test_searches_by_email_name_and_phone(self):
        self.assertEqual(self.emails(search="customer@"), [self.customer.email])
        self.assertEqual(self.emails(search="asha rao"), [self.customer.email])
        self.assertEqual(self.emails(search="98765"), [self.seller.email])

    def test_filters_by_role(self):
        self.assertEqual(self.emails(role="SELLER"), [self.seller.email])

    def test_filters_by_account_status(self):
        self.act(self.customer, "suspend")
        self.act(self.seller, "deactivate")

        self.assertEqual(self.emails(status="SUSPENDED"), [self.customer.email])
        self.assertEqual(self.emails(status="DEACTIVATED"), [self.seller.email])
        self.assertEqual(self.emails(status="ACTIVE"), [self.admin.email])

    def test_rejects_unknown_filters(self):
        self.assertEqual(self.client.get(LIST_URL, {"role": "OWNER"}).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.get(LIST_URL, {"status": "GONE"}).status_code, status.HTTP_400_BAD_REQUEST)

    def test_paginates(self):
        response = self.client.get(LIST_URL, {"page_size": 2, "page": 2})

        self.assertEqual(len(response.data["data"]["results"]), 1)

    def test_detail_includes_shop_summary(self):
        shop = create_shop(self.seller)

        response = self.client.get(user_url(self.seller.id))

        self.assertEqual(response.data["data"]["user"]["shop"]["id"], shop.id)
        self.assertEqual(response.data["data"]["actions"], [])

    def test_unknown_user_returns_not_found(self):
        self.assertEqual(self.client.get(user_url(99999)).status_code, status.HTTP_404_NOT_FOUND)


class AdminUserStatusTests(UserAdminTestCase):

    def test_suspension_records_reason_and_audit_entry(self):
        response = self.act(self.customer, "suspend")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["user"]["account_status"], AccountStatus.SUSPENDED)
        self.assertEqual(response.data["data"]["user"]["status_reason"], REASON["reason"])
        self.assertIsNotNone(response.data["data"]["user"]["suspended_at"])
        entry = UserAdminAction.objects.get(user=self.customer)
        self.assertEqual((entry.action, entry.performed_by), (AccountAction.SUSPEND, self.admin))

    def test_reason_is_required(self):
        for action in ("suspend", "deactivate"):
            for payload in ({}, {"reason": "  "}):
                with self.subTest(action=action, payload=payload):
                    response = self.act(self.customer, action, payload)

                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("reason", response.data["errors"])
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_active)

    def test_reactivation_restores_access_and_clears_reason(self):
        self.act(self.customer, "suspend")

        response = self.act(self.customer, "reactivate", {})

        self.assertEqual(response.data["data"]["user"]["account_status"], AccountStatus.ACTIVE)
        self.assertEqual(response.data["data"]["user"]["status_reason"], "")
        self.assertIsNone(response.data["data"]["user"]["suspended_at"])
        self.assertEqual(len(response.data["data"]["actions"]), 2)
        self.client.credentials()
        login = self.client.post(LOGIN_URL, {"email": self.customer.email, "password": STRONG_PASSWORD})
        self.assertEqual(login.status_code, status.HTTP_200_OK)

    def test_suspended_account_can_be_deactivated(self):
        self.act(self.customer, "suspend")

        response = self.act(self.customer, "deactivate")

        self.assertEqual(response.data["data"]["user"]["account_status"], AccountStatus.DEACTIVATED)

    def test_invalid_transitions_conflict(self):
        self.assertEqual(self.act(self.customer, "reactivate", {}).status_code, status.HTTP_409_CONFLICT)
        self.act(self.customer, "deactivate")
        self.assertEqual(self.act(self.customer, "suspend").status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.act(self.customer, "deactivate").status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(UserAdminAction.objects.count(), 1)

    def test_existing_tokens_stop_working_immediately(self):
        for action in ("suspend", "deactivate"):
            with self.subTest(action=action):
                user = create_user(email=f"{action}@example.com")
                refresh = RefreshToken.for_user(user)
                self.authenticate(self.admin)
                self.act(user, action)

                self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
                self.assertEqual(self.client.get(ME_URL).status_code, status.HTTP_401_UNAUTHORIZED)
                self.client.credentials()
                refreshed = self.client.post(REFRESH_URL, {"refresh": str(refresh)})
                self.assertEqual(refreshed.status_code, status.HTTP_401_UNAUTHORIZED)
                login = self.client.post(LOGIN_URL, {"email": user.email, "password": STRONG_PASSWORD})
                self.assertEqual(login.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_cannot_change_own_account(self):
        for action in ("suspend", "deactivate"):
            with self.subTest(action=action):
                self.assertEqual(self.act(self.admin, action).status_code, status.HTTP_403_FORBIDDEN)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_other_admin_accounts_are_protected(self):
        other_admin = create_admin(email="other.admin@example.com")
        staff = create_user(email="staff@example.com", is_staff=True)

        for protected in (other_admin, staff):
            with self.subTest(user=protected.email):
                self.assertEqual(self.act(protected, "suspend").status_code, status.HTTP_403_FORBIDDEN)

    def test_role_and_privileges_cannot_be_changed_through_actions(self):
        response = self.act(self.customer, "suspend", {**REASON, "role": "ADMIN", "is_staff": True})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.role, User.Role.CUSTOMER)
        self.assertTrue(self.customer.is_active)

    def test_only_admins_can_manage_users(self):
        for user in (self.customer, self.seller):
            self.authenticate(user)
            with self.subTest(role=user.role):
                self.assertEqual(self.client.get(LIST_URL).status_code, status.HTTP_403_FORBIDDEN)
                self.assertEqual(self.client.get(user_url(self.admin.id)).status_code, status.HTTP_403_FORBIDDEN)
                self.assertEqual(self.act(self.seller, "suspend").status_code, status.HTTP_403_FORBIDDEN)
        self.client.credentials()
        self.assertEqual(self.client.get(LIST_URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_suspended_sellers_products_are_hidden_until_reactivation(self):
        shop = create_shop(self.seller, Shop.ApprovalStatus.APPROVED)
        create_product(shop, create_category())
        shop_products_url = reverse("shop_products:list", args=[shop.slug])

        self.act(self.seller, "suspend")

        self.assertEqual(self.client.get(PRODUCTS_URL).data["data"]["count"], 0)
        self.assertEqual(self.client.get(shop_products_url).status_code, status.HTTP_404_NOT_FOUND)
        self.act(self.seller, "reactivate", {})
        self.assertEqual(self.client.get(PRODUCTS_URL).data["data"]["count"], 1)


class AccountStatusConstraintTests(ApiTestCase):

    def test_active_user_cannot_have_suspension_date(self):
        user = create_user()

        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.filter(pk=user.pk).update(suspended_at=timezone.now())

    def test_previously_inactive_users_are_reported_as_deactivated(self):
        self.assertEqual(create_user(is_active=False).account_status, AccountStatus.DEACTIVATED)

    def test_suspension_audit_requires_reason(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            UserAdminAction.objects.create(user=create_user(), action=AccountAction.SUSPEND, reason="")
