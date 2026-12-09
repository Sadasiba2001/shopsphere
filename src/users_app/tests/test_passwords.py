import re
from datetime import datetime, timedelta
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status

from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase, create_user

CHANGE_PASSWORD_URL = reverse("users:change-password")
FORGOT_PASSWORD_URL = reverse("users:forgot-password")
RESET_PASSWORD_URL = reverse("users:reset-password")
LOGIN_URL = reverse("users:login")
ME_URL = reverse("users:me")
NEW_PASSWORD = "Silver-Lantern-4821!"


def reset_credentials(user):
    return {
        "uid": urlsafe_base64_encode(force_bytes(user.pk)),
        "token": default_token_generator.make_token(user),
    }


class ChangePasswordTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="kiran@example.com")
        self.authenticate(self.user)

    def test_changes_password(self):
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {"current_password": STRONG_PASSWORD, "new_password": NEW_PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("data", response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

    def test_existing_access_token_is_revoked_after_change(self):
        self.client.post(
            CHANGE_PASSWORD_URL,
            {"current_password": STRONG_PASSWORD, "new_password": NEW_PASSWORD},
            format="json",
        )

        self.assertEqual(self.client.get(ME_URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_incorrect_current_password(self):
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {"current_password": "wrong-password", "new_password": NEW_PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("current_password", response.data["errors"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG_PASSWORD))

    def test_rejects_invalid_new_password(self):
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {"current_password": STRONG_PASSWORD, "new_password": "password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data["errors"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG_PASSWORD))

    def test_requires_authentication(self):
        self.client.credentials()

        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {"current_password": STRONG_PASSWORD, "new_password": NEW_PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


@override_settings(APP_ENV="DEV")
class ForgotPasswordTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="kiran@example.com")

    def test_existing_and_unknown_emails_get_identical_responses(self):
        existing = self.client.post(FORGOT_PASSWORD_URL, {"email": "kiran@example.com"}, format="json")
        unknown = self.client.post(FORGOT_PASSWORD_URL, {"email": "ghost@example.com"}, format="json")

        self.assertEqual(existing.status_code, status.HTTP_200_OK)
        self.assertEqual(existing.status_code, unknown.status_code)
        self.assertEqual(existing.data, unknown.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["kiran@example.com"])

    def test_response_does_not_expose_reset_token(self):
        response = self.client.post(FORGOT_PASSWORD_URL, {"email": "kiran@example.com"}, format="json")

        token = self._reset_link_query(mail.outbox[0].body)["token"][0]
        self.assertNotIn(token, response.content.decode())
        self.assertNotIn("data", response.data)

    def test_email_link_resets_password(self):
        self.client.post(FORGOT_PASSWORD_URL, {"email": "kiran@example.com"}, format="json")
        query = self._reset_link_query(mail.outbox[0].body)

        response = self.client.post(
            RESET_PASSWORD_URL,
            {"uid": query["uid"][0], "token": query["token"][0], "new_password": NEW_PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

    def test_inactive_user_receives_no_email(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(FORGOT_PASSWORD_URL, {"email": "kiran@example.com"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_rejects_invalid_email_format(self):
        response = self.client.post(FORGOT_PASSWORD_URL, {"email": "not-an-email"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_mail_failure_keeps_response_identical(self):
        with mock.patch(
            "src.notifications_app.services.email_senders.EmailMultiAlternatives.send",
            side_effect=ConnectionRefusedError,
        ), self.assertLogs("src.notifications_app.services.email_service", level="ERROR"):
            response = self.client.post(FORGOT_PASSWORD_URL, {"email": "kiran@example.com"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @staticmethod
    def _reset_link_query(email_body):
        link = re.search(rf"{re.escape(settings.PASSWORD_RESET_FRONTEND_URL)}\?\S+", email_body).group(0)
        return parse_qs(urlparse(link).query)


class ResetPasswordTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="kiran@example.com")

    def test_valid_token_resets_password(self):
        payload = {**reset_credentials(self.user), "new_password": NEW_PASSWORD}

        response = self.client.post(RESET_PASSWORD_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        login = self.client.post(LOGIN_URL, {"email": "kiran@example.com", "password": NEW_PASSWORD}, format="json")
        self.assertEqual(login.status_code, status.HTTP_200_OK)

    def test_token_cannot_be_reused(self):
        payload = {**reset_credentials(self.user), "new_password": NEW_PASSWORD}
        self.client.post(RESET_PASSWORD_URL, payload, format="json")

        response = self.client.post(RESET_PASSWORD_URL, {**payload, "new_password": "Second-Strong-Pass-55"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_invalid_token(self):
        payload = {**reset_credentials(self.user), "token": "invalid-token", "new_password": NEW_PASSWORD}

        response = self.client.post(RESET_PASSWORD_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data["errors"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG_PASSWORD))

    def test_rejects_expired_token(self):
        issued_at = datetime.now() - timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT + 60)
        with mock.patch.object(PasswordResetTokenGenerator, "_now", return_value=issued_at):
            credentials = reset_credentials(self.user)

        response = self.client.post(RESET_PASSWORD_URL, {**credentials, "new_password": NEW_PASSWORD}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data["errors"])

    def test_rejects_malformed_uid(self):
        payload = {"uid": "%%%", "token": default_token_generator.make_token(self.user), "new_password": NEW_PASSWORD}

        response = self.client.post(RESET_PASSWORD_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data["errors"])

    def test_rejects_weak_new_password(self):
        payload = {**reset_credentials(self.user), "new_password": "kiran@example.com"}

        response = self.client.post(RESET_PASSWORD_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data["errors"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG_PASSWORD))
