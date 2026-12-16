from django.core.cache import caches
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from src.users_app.models import User

STRONG_PASSWORD = "Bright-Harbor-2026!"


def create_user(email="user@example.com", password=STRONG_PASSWORD, role=User.Role.CUSTOMER, **extra_fields):
    extra_fields.setdefault("first_name", "Test")
    return User.objects.create_user(email=email, password=password, role=role, **extra_fields)


class ApiTestCase(APITestCase):

    def setUp(self):
        for configured_cache in caches.all():
            configured_cache.clear()

    def authenticate(self, user):
        access_token = RefreshToken.for_user(user).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
