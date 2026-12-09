import os
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import path
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from src.users_app.models import User
from src.users_app.permissions import IsAdmin, IsCustomer, IsSeller
from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase, create_user


class CustomerOnlyProbe(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        return Response({"success": True})


class SellerOnlyProbe(APIView):
    permission_classes = [IsSeller]

    def post(self, request):
        return Response({"success": True})


class AdminOnlyProbe(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        return Response({"success": True})


urlpatterns = [
    path("customer-only/", CustomerOnlyProbe.as_view()),
    path("seller-only/", SellerOnlyProbe.as_view()),
    path("admin-only/", AdminOnlyProbe.as_view()),
]


def request_for(user):
    return SimpleNamespace(user=user)


class RolePermissionUnitTests(SimpleTestCase):

    def test_each_role_passes_only_its_own_permission(self):
        users = {
            User.Role.CUSTOMER: User(role=User.Role.CUSTOMER),
            User.Role.SELLER: User(role=User.Role.SELLER),
            User.Role.ADMIN: User(role=User.Role.ADMIN, is_staff=True),
        }
        permissions = {User.Role.CUSTOMER: IsCustomer(), User.Role.SELLER: IsSeller(), User.Role.ADMIN: IsAdmin()}

        for permission_role, permission in permissions.items():
            for user_role, user in users.items():
                with self.subTest(permission=permission_role, user=user_role):
                    self.assertEqual(permission.has_permission(request_for(user), None), permission_role == user_role)

    def test_admin_role_without_staff_flag_is_denied(self):
        user = User(role=User.Role.ADMIN, is_staff=False)

        self.assertFalse(IsAdmin().has_permission(request_for(user), None))

    def test_anonymous_user_is_denied_everywhere(self):
        for permission in (IsCustomer(), IsSeller(), IsAdmin()):
            with self.subTest(permission=type(permission).__name__):
                self.assertFalse(permission.has_permission(request_for(AnonymousUser()), None))


@override_settings(ROOT_URLCONF=__name__)
class RolePermissionApiTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.customer = create_user(email="customer@example.com", role=User.Role.CUSTOMER)
        self.seller = create_user(email="seller@example.com", role=User.Role.SELLER, phone="9876543210")
        self.admin = User.objects.create_superuser(email="admin@example.com", password=STRONG_PASSWORD, first_name="Admin")

    def assert_access(self, user, url, expected_status):
        self.authenticate(user)
        self.assertEqual(self.client.post(url, {}, format="json").status_code, expected_status)

    def test_customer_cannot_access_seller_or_admin_endpoints(self):
        self.assert_access(self.customer, "/customer-only/", status.HTTP_200_OK)
        self.assert_access(self.customer, "/seller-only/", status.HTTP_403_FORBIDDEN)
        self.assert_access(self.customer, "/admin-only/", status.HTTP_403_FORBIDDEN)

    def test_seller_cannot_access_admin_endpoints(self):
        self.assert_access(self.seller, "/seller-only/", status.HTTP_200_OK)
        self.assert_access(self.seller, "/admin-only/", status.HTTP_403_FORBIDDEN)
        self.assert_access(self.seller, "/customer-only/", status.HTTP_403_FORBIDDEN)

    def test_admin_can_access_admin_endpoints(self):
        self.assert_access(self.admin, "/admin-only/", status.HTTP_200_OK)

    def test_role_in_payload_is_not_trusted(self):
        self.authenticate(self.customer)

        response = self.client.post("/admin-only/", {"role": User.Role.ADMIN, "is_staff": True}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(response.data["success"])

    def test_anonymous_request_is_unauthenticated(self):
        response = self.client.post("/seller-only/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AdminAccountCreationTests(TestCase):

    def test_createsuperuser_creates_admin_role(self):
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": STRONG_PASSWORD}):
            call_command(
                "createsuperuser",
                interactive=False,
                email="Root@Example.com",
                first_name="Root",
                verbosity=0,
            )

        admin = User.objects.get(email="root@example.com")
        self.assertEqual(admin.role, User.Role.ADMIN)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password(STRONG_PASSWORD))
