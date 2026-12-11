from django.urls import reverse

from src.customers_app.tests.helpers import CustomerApiTestCase
from src.users_app.models import User
from src.users_app.tests.helpers import STRONG_PASSWORD

PROFILE_URL = reverse("users:me")
CHANGE_PASSWORD_URL = reverse("users:change-password")


class CustomerProfileTests(CustomerApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.customer)

    def test_customer_views_own_profile(self):
        response = self.client.get(PROFILE_URL)

        self.assertEqual(response.status_code, 200)
        user = response.data["data"]["user"]
        self.assertEqual(user["id"], self.customer.id)
        self.assertEqual(user["email"], "customer@example.com")
        self.assertEqual(user["role"], User.Role.CUSTOMER)
        self.assertNotIn("password", user)

    def test_customer_updates_names_and_phone(self):
        response = self.client.patch(
            PROFILE_URL,
            {"first_name": "Asha", "last_name": "Rao", "phone": "+919876543210"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual((self.customer.first_name, self.customer.last_name), ("Asha", "Rao"))

    def test_customer_cannot_change_role_permissions_or_email(self):
        for field_name, value in (
            ("role", User.Role.ADMIN),
            ("is_staff", True),
            ("is_superuser", True),
            ("email", "new@example.com"),
        ):
            response = self.client.patch(PROFILE_URL, {field_name: value}, format="json")
            self.assertEqual(response.status_code, 400, field_name)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.role, User.Role.CUSTOMER)
        self.assertFalse(self.customer.is_staff)
        self.assertEqual(self.customer.email, "customer@example.com")

    def test_profile_never_returns_another_users_data(self):
        response = self.client.get(PROFILE_URL, {"id": self.other_customer.id})

        self.assertEqual(response.data["data"]["user"]["id"], self.customer.id)

    def test_customer_changes_password(self):
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {"current_password": STRONG_PASSWORD, "new_password": "Quiet-Meadow-2027!"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.check_password("Quiet-Meadow-2027!"))

    def test_customer_cannot_use_seller_or_admin_apis(self):
        for name in (
            "products:my-list",
            "products:admin-list",
            "shops:admin-list",
            "inventory:my-list",
            "inventory:admin-list",
        ):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)
