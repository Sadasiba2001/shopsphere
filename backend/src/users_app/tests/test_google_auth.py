import json
from unittest import mock

from django.utils import timezone
from rest_framework.throttling import SimpleRateThrottle

from src.shops_app.tests.helpers import create_admin, create_seller
from src.users_app.models import GoogleAccount, User
from src.users_app.services.deletion.account_data_removal import AccountDataRemoval
from src.users_app.tests.google_helpers import (
    GOOGLE_ACCOUNT_URL,
    GOOGLE_LOGIN_URL,
    GoogleAuthApiTestCase,
    google_identity,
    link_google,
)
from src.users_app.tests.helpers import STRONG_PASSWORD, create_user

NEW_EMAIL = "new.shopper@gmail.com"


def rates(**overrides):
    return mock.patch.dict(SimpleRateThrottle.THROTTLE_RATES, overrides)


class GoogleRegistrationTests(GoogleAuthApiTestCase):

    def test_new_google_user_becomes_a_customer(self):
        token = self.verifier.add("new-token", google_identity(NEW_EMAIL, subject="google-123"))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertTrue(data["created"])
        self.assertEqual(data["user"]["email"], NEW_EMAIL)
        self.assertEqual(data["user"]["role"], User.Role.CUSTOMER)
        self.assertEqual(set(data["tokens"]), {"access", "refresh"})
        user = User.objects.get(email=NEW_EMAIL)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff)
        self.assertEqual(GoogleAccount.objects.get(user=user).subject, "google-123")

    def test_request_cannot_choose_a_role(self):
        token = self.verifier.add("new-token", google_identity(NEW_EMAIL))

        response = self.google_login(token, role=User.Role.SELLER)

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(email=NEW_EMAIL).exists())

    def test_unverified_google_email_is_rejected(self):
        token = self.verifier.add("unverified", google_identity(NEW_EMAIL, email_verified=False))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 401)
        self.assertFalse(User.objects.filter(email=NEW_EMAIL).exists())

    def test_invalid_or_expired_token_is_rejected(self):
        response = self.google_login("forged-or-expired-token")

        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.data["success"])
        self.assertEqual(GoogleAccount.objects.count(), 0)

    def test_missing_token_is_rejected(self):
        self.assertEqual(self.client.post(GOOGLE_LOGIN_URL, {}, format="json").status_code, 400)

    def test_response_never_echoes_the_google_token(self):
        token = self.verifier.add("secret-google-token-value", google_identity(NEW_EMAIL))

        response = self.google_login(token)

        self.assertNotIn(token, json.dumps(response.data, default=str))


class GoogleLoginTests(GoogleAuthApiTestCase):

    def setUp(self):
        super().setUp()
        self.customer = create_user(email="customer@example.com")
        link_google(self.customer, subject="google-customer")
        self.token = self.verifier.add("customer-token", google_identity(self.customer.email, "google-customer"))

    def test_linked_customer_signs_in_without_a_new_account(self):
        response = self.google_login(self.token)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(response.data["data"]["created"])
        self.assertEqual(response.data["data"]["user"]["id"], self.customer.id)
        self.assertEqual(User.objects.filter(email=self.customer.email).count(), 1)
        self.customer.refresh_from_db()
        self.assertIsNotNone(self.customer.last_login)

    def test_issued_access_token_works_for_the_api(self):
        access = self.google_login(self.token).data["data"]["tokens"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        self.assertEqual(self.client.get("/api/users/me/").data["data"]["user"]["id"], self.customer.id)

    def test_subject_identifies_the_account_even_if_google_email_changes(self):
        token = self.verifier.add("renamed", google_identity("renamed@gmail.com", "google-customer"))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["user"]["id"], self.customer.id)

    def test_existing_password_account_is_not_taken_over_by_email(self):
        other = create_user(email="victim@example.com")
        token = self.verifier.add("attacker", google_identity(other.email, "attacker-subject"))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 409)
        self.assertNotIn("tokens", response.data.get("data") or {})
        self.assertFalse(GoogleAccount.objects.filter(user=other).exists())

    def test_email_match_is_case_insensitive_for_duplicates(self):
        create_user(email="mixed.case@example.com")
        token = self.verifier.add("mixed", google_identity("mixed.case@example.com", "other-subject"))

        self.assertEqual(self.google_login(token).status_code, 409)
        self.assertEqual(User.objects.filter(email__iexact="mixed.case@example.com").count(), 1)

    def test_suspended_and_deactivated_accounts_cannot_sign_in(self):
        for changes in ({"is_active": False, "suspended_at": timezone.now()}, {"is_active": False}):
            with self.subTest(changes=changes):
                User.objects.filter(pk=self.customer.pk).update(**changes)

                response = self.google_login(self.token)

                self.assertEqual(response.status_code, 403)
                self.assertNotIn("tokens", response.data.get("data") or {})
                User.objects.filter(pk=self.customer.pk).update(is_active=True, suspended_at=None)

    def test_deleted_account_releases_its_google_link(self):
        AccountDataRemoval().remove(self.customer, None)

        self.assertFalse(GoogleAccount.objects.filter(user=self.customer).exists())
        response = self.google_login(self.token)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotEqual(response.data["data"]["user"]["id"], self.customer.id)


class GoogleRoleTests(GoogleAuthApiTestCase):

    def test_linked_seller_keeps_the_seller_role(self):
        seller = create_seller()
        link_google(seller)
        token = self.verifier.add("seller", google_identity(seller.email))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["user"]["role"], User.Role.SELLER)

    def test_unlinked_seller_email_is_not_signed_in_or_converted(self):
        seller = create_seller()
        token = self.verifier.add("seller", google_identity(seller.email))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 409)
        seller.refresh_from_db()
        self.assertEqual(seller.role, User.Role.SELLER)

    def test_admins_cannot_sign_in_with_google(self):
        admin = create_admin()
        link_google(admin)
        token = self.verifier.add("admin", google_identity(admin.email))

        response = self.google_login(token)

        self.assertEqual(response.status_code, 403)
        self.assertNotIn("tokens", response.data.get("data") or {})


class GoogleLinkTests(GoogleAuthApiTestCase):

    def setUp(self):
        super().setUp()
        self.customer = create_user(email="customer@example.com")
        self.token = self.verifier.add("customer-token", google_identity(self.customer.email, "google-customer"))
        self.authenticate(self.customer)

    def test_customer_links_google_then_signs_in_with_it(self):
        response = self.link(self.token, STRONG_PASSWORD)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["data"]["google"]["connected"])
        self.assertTrue(self.client.get(GOOGLE_ACCOUNT_URL).data["data"]["google"]["connected"])
        self.client.credentials()
        login = self.google_login(self.token)
        self.assertEqual(login.status_code, 200, login.data)
        self.assertEqual(login.data["data"]["user"]["id"], self.customer.id)

    def test_status_is_not_connected_before_linking(self):
        self.assertFalse(self.client.get(GOOGLE_ACCOUNT_URL).data["data"]["google"]["connected"])

    def test_linking_requires_the_current_password(self):
        response = self.link(self.token, "wrong-password")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(GoogleAccount.objects.exists())

    def test_google_email_must_match_the_account(self):
        token = self.verifier.add("other", google_identity("someone.else@gmail.com"))

        self.assertEqual(self.link(token, STRONG_PASSWORD).status_code, 400)
        self.assertFalse(GoogleAccount.objects.exists())

    def test_unverified_google_email_cannot_be_linked(self):
        token = self.verifier.add("unverified", google_identity(self.customer.email, email_verified=False))

        self.assertEqual(self.link(token, STRONG_PASSWORD).status_code, 401)

    def test_invalid_token_cannot_be_linked(self):
        self.assertEqual(self.link("forged", STRONG_PASSWORD).status_code, 401)

    def test_account_can_link_only_one_google_account(self):
        self.link(self.token, STRONG_PASSWORD)
        second = self.verifier.add("second", google_identity(self.customer.email, "another-subject"))

        self.assertEqual(self.link(second, STRONG_PASSWORD).status_code, 409)

    def test_google_account_cannot_be_linked_to_two_accounts(self):
        other = create_user(email="other@example.com")
        link_google(other, subject="google-customer")

        self.assertEqual(self.link(self.token, STRONG_PASSWORD).status_code, 409)

    def test_seller_can_link_google(self):
        seller = create_seller()
        self.authenticate(seller)
        token = self.verifier.add("seller", google_identity(seller.email))

        self.assertEqual(self.link(token, STRONG_PASSWORD).status_code, 200)

    def test_admin_cannot_link_google(self):
        admin = create_admin()
        self.authenticate(admin)
        token = self.verifier.add("admin", google_identity(admin.email))

        self.assertEqual(self.link(token, STRONG_PASSWORD).status_code, 403)
        self.assertFalse(GoogleAccount.objects.exists())

    def test_signed_out_users_cannot_link_or_read_status(self):
        self.client.credentials()

        self.assertEqual(self.link(self.token, STRONG_PASSWORD).status_code, 401)
        self.assertEqual(self.client.get(GOOGLE_ACCOUNT_URL).status_code, 401)


class GoogleRateLimitTests(GoogleAuthApiTestCase):

    def test_google_login_is_rate_limited_per_ip(self):
        with rates(google_login="2/minute"):
            statuses = [self.google_login("bad-token").status_code for _ in range(3)]

        self.assertEqual(statuses, [401, 401, 429])

    def test_google_linking_is_rate_limited_per_user(self):
        customer = create_user(email="customer@example.com")
        self.authenticate(customer)

        with rates(google_link="1/hour"):
            statuses = [self.link("bad-token", "wrong-password").status_code for _ in range(2)]

        self.assertEqual(statuses, [400, 429])
