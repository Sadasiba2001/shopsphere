from django.urls import reverse
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase, create_user

LOGIN_URL = reverse("users:login")
REFRESH_URL = reverse("users:token-refresh")
ME_URL = reverse("users:me")
INVALID_CREDENTIALS_MESSAGE = "Invalid email or password."


class LoginTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="ravi@example.com")

    def test_returns_tokens_and_profile_for_valid_credentials(self):
        response = self.client.post(LOGIN_URL, {"email": "ravi@example.com", "password": STRONG_PASSWORD}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        self.assertEqual(set(response.data["data"]["tokens"]), {"access", "refresh"})
        self.assertEqual(response.data["data"]["user"]["email"], "ravi@example.com")
        self.assertNotIn("password", response.data["data"]["user"])
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.last_login)

    def test_email_is_case_insensitive(self):
        response = self.client.post(LOGIN_URL, {"email": "RAVI@Example.com", "password": STRONG_PASSWORD}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_rejects_invalid_password(self):
        response = self.client.post(LOGIN_URL, {"email": "ravi@example.com", "password": "wrong-password"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data["success"])
        self.assertEqual(response.data["message"], INVALID_CREDENTIALS_MESSAGE)

    def test_rejects_unknown_email_with_same_message(self):
        response = self.client.post(LOGIN_URL, {"email": "nobody@example.com", "password": STRONG_PASSWORD}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["message"], INVALID_CREDENTIALS_MESSAGE)

    def test_rejects_inactive_user(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(LOGIN_URL, {"email": "ravi@example.com", "password": STRONG_PASSWORD}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("data", response.data)

    def test_rejects_missing_fields(self):
        response = self.client.post(LOGIN_URL, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data["errors"]), {"email", "password"})


class TokenRefreshTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="ravi@example.com")
        self.refresh_token = str(RefreshToken.for_user(self.user))

    def test_returns_new_access_token(self):
        response = self.client.post(REFRESH_URL, {"refresh": self.refresh_token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access_token = response.data["data"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        self.assertEqual(self.client.get(ME_URL).status_code, status.HTTP_200_OK)

    def test_rejects_malformed_refresh_token(self):
        response = self.client.post(REFRESH_URL, {"refresh": "not-a-token"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data["success"])

    def test_rejects_access_token_used_as_refresh_token(self):
        access_token = str(RefreshToken.for_user(self.user).access_token)

        response = self.client.post(REFRESH_URL, {"refresh": access_token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_refresh_token_of_inactive_user(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(REFRESH_URL, {"refresh": self.refresh_token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_refresh_token_of_deleted_user(self):
        self.user.delete()

        response = self.client.post(REFRESH_URL, {"refresh": self.refresh_token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_refresh_token_issued_before_password_change(self):
        self.user.set_password("Another-Strong-Pass-77")
        self.user.save()

        response = self.client.post(REFRESH_URL, {"refresh": self.refresh_token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rejects_missing_refresh_token(self):
        response = self.client.post(REFRESH_URL, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("refresh", response.data["errors"])
