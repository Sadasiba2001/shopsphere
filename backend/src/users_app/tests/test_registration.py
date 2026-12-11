from django.urls import reverse
from rest_framework import status

from src.users_app.models import User
from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase, create_user

CUSTOMER_URL = reverse("users:register-customer")
SELLER_URL = reverse("users:register-seller")


def registration_payload(**overrides):
    payload = {
        "email": "asha@example.com",
        "password": STRONG_PASSWORD,
        "first_name": "Asha",
        "last_name": "Rao",
        "phone": "+919876543210",
    }
    payload.update(overrides)
    return payload


class CustomerRegistrationTests(ApiTestCase):

    def test_registers_customer_with_customer_role(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["success"])
        user_data = response.data["data"]["user"]
        self.assertEqual(user_data["role"], User.Role.CUSTOMER)
        self.assertEqual(user_data["email"], "asha@example.com")
        self.assertNotIn("password", user_data)
        self.assertTrue(User.objects.filter(email="asha@example.com", role=User.Role.CUSTOMER).exists())

    def test_customer_phone_is_optional(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(phone=""), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_stores_password_hashed(self):
        self.client.post(CUSTOMER_URL, registration_payload(), format="json")

        user = User.objects.get(email="asha@example.com")
        self.assertNotEqual(user.password, STRONG_PASSWORD)
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertTrue(user.check_password(STRONG_PASSWORD))

    def test_stores_email_in_lowercase(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(email="Asha@Example.COM"), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["user"]["email"], "asha@example.com")

    def test_rejects_duplicate_email_case_insensitively(self):
        create_user(email="asha@example.com")

        response = self.client.post(CUSTOMER_URL, registration_payload(email="ASHA@example.com"), format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(response.data["success"])
        self.assertIn("email", response.data["errors"])
        self.assertEqual(User.objects.count(), 1)

    def test_rejects_invalid_email(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(email="not-an-email"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data["errors"])

    def test_rejects_missing_required_fields(self):
        response = self.client.post(CUSTOMER_URL, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data["errors"]), {"email", "password", "first_name"})

    def test_rejects_weak_password(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(password="12345678"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data["errors"])
        self.assertFalse(User.objects.exists())

    def test_rejects_password_similar_to_email(self):
        response = self.client.post(
            CUSTOMER_URL,
            registration_payload(email="bluepelican@example.com", password="bluepelican"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data["errors"])

    def test_rejects_invalid_phone(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(phone="call-me"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone", response.data["errors"])

    def test_rejects_attempt_to_register_as_admin(self):
        response = self.client.post(CUSTOMER_URL, registration_payload(role="ADMIN"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", response.data["errors"])
        self.assertFalse(User.objects.exists())

    def test_rejects_privileged_flags(self):
        response = self.client.post(
            CUSTOMER_URL,
            registration_payload(is_staff=True, is_superuser=True),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data["errors"]), {"is_staff", "is_superuser"})
        self.assertFalse(User.objects.exists())


class SellerRegistrationTests(ApiTestCase):

    def test_registers_seller_with_seller_role(self):
        response = self.client.post(SELLER_URL, registration_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["user"]["role"], User.Role.SELLER)
        user = User.objects.get(email="asha@example.com")
        self.assertEqual(user.role, User.Role.SELLER)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_seller_requires_phone(self):
        payload = registration_payload()
        del payload["phone"]

        response = self.client.post(SELLER_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone", response.data["errors"])
        self.assertFalse(User.objects.exists())

    def test_rejects_duplicate_email(self):
        create_user(email="asha@example.com")

        response = self.client.post(SELLER_URL, registration_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_rejects_attempt_to_register_as_admin(self):
        response = self.client.post(SELLER_URL, registration_payload(role="ADMIN"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", response.data["errors"])
        self.assertFalse(User.objects.exists())


class LegacyRegistrationEndpointTests(ApiTestCase):

    def test_generic_registration_endpoint_is_removed(self):
        response = self.client.post("/api/users/register/", registration_payload(role="CUSTOMER"), format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
