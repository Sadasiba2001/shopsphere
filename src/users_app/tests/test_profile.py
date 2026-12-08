from django.urls import reverse
from rest_framework import status

from src.users_app.models import User
from src.users_app.tests.helpers import ApiTestCase, create_user

ME_URL = reverse("users:me")
PROFILE_FIELDS = {"id", "email", "first_name", "last_name", "phone", "role", "date_joined"}


class ProfileRetrievalTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="meera@example.com", first_name="Meera")
        self.other_user = create_user(email="other@example.com", first_name="Other")

    def test_authenticated_user_views_own_profile(self):
        self.authenticate(self.user)

        response = self.client.get(ME_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(response.data["data"]["user"]), PROFILE_FIELDS)
        self.assertEqual(response.data["data"]["user"]["email"], "meera@example.com")

    def test_anonymous_user_cannot_view_profile(self):
        response = self.client.get(ME_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data["success"])

    def test_invalid_token_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid-token")

        response = self.client.get(ME_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_client_supplied_user_id_is_ignored(self):
        self.authenticate(self.user)

        response = self.client.get(ME_URL, {"id": self.other_user.id, "user_id": self.other_user.id})

        self.assertEqual(response.data["data"]["user"]["id"], self.user.id)
        self.assertEqual(response.data["data"]["user"]["email"], "meera@example.com")

    def test_other_user_profile_path_does_not_exist(self):
        self.authenticate(self.user)

        response = self.client.get(f"{ME_URL}{self.other_user.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ProfileUpdateTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.user = create_user(email="meera@example.com", first_name="Meera")
        self.authenticate(self.user)

    def test_updates_permitted_fields(self):
        response = self.client.patch(
            ME_URL,
            {"first_name": "Meera K", "last_name": "Nair", "phone": "9876543210"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["user"]["last_name"], "Nair")
        self.user.refresh_from_db()
        self.assertEqual((self.user.first_name, self.user.last_name, self.user.phone), ("Meera K", "Nair", "9876543210"))

    def test_rejects_role_change(self):
        response = self.client.patch(ME_URL, {"role": User.Role.ADMIN}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", response.data["errors"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.CUSTOMER)

    def test_rejects_email_change(self):
        response = self.client.patch(ME_URL, {"email": "new@example.com"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data["errors"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "meera@example.com")

    def test_rejects_privilege_flag_changes(self):
        response = self.client.patch(
            ME_URL,
            {"first_name": "Meera", "is_staff": True, "is_superuser": True, "is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data["errors"]), {"is_staff", "is_superuser", "is_active"})
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)
        self.assertTrue(self.user.is_active)

    def test_rejects_empty_update(self):
        response = self.client.patch(ME_URL, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_invalid_phone(self):
        response = self.client.patch(ME_URL, {"phone": "12"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone", response.data["errors"])

    def test_seller_cannot_remove_phone(self):
        seller = create_user(email="seller@example.com", role=User.Role.SELLER, phone="9876543210")
        self.authenticate(seller)

        response = self.client.patch(ME_URL, {"phone": ""}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone", response.data["errors"])
        seller.refresh_from_db()
        self.assertEqual(seller.phone, "9876543210")

    def test_anonymous_user_cannot_update_profile(self):
        self.client.credentials()

        response = self.client.patch(ME_URL, {"first_name": "Hacker"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
