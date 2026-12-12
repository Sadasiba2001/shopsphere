from unittest import mock

from django.urls import reverse

from src.users_app.exceptions import InvalidGoogleToken
from src.users_app.models import GoogleAccount
from src.users_app.services.google_token_verifier import GoogleIdentity
from src.users_app.tests.helpers import ApiTestCase

GOOGLE_LOGIN_URL = reverse("users:login-google")
GOOGLE_ACCOUNT_URL = reverse("users:me-google")


def google_identity(email, subject=None, email_verified=True, first_name="Asha", last_name="Rao"):
    return GoogleIdentity(
        subject=subject or f"sub-{email}",
        email=email,
        email_verified=email_verified,
        first_name=first_name,
        last_name=last_name,
    )


class FakeGoogleVerifier:

    def __init__(self):
        self.identities = {}

    def add(self, token, identity):
        self.identities[token] = identity
        return token

    def verify(self, token):
        if token not in self.identities:
            raise InvalidGoogleToken()
        return self.identities[token]


def link_google(user, subject=None):
    return GoogleAccount.objects.create(user=user, subject=subject or f"sub-{user.email}", email=user.email)


class GoogleAuthApiTestCase(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.verifier = FakeGoogleVerifier()
        verifier_patch = mock.patch(
            "src.users_app.services.google_auth_service.GoogleTokenVerifier",
            return_value=self.verifier,
        )
        verifier_patch.start()
        self.addCleanup(verifier_patch.stop)

    def google_login(self, token, **extra_fields):
        return self.client.post(GOOGLE_LOGIN_URL, {"id_token": token, **extra_fields}, format="json")

    def link(self, token, password):
        return self.client.post(GOOGLE_ACCOUNT_URL, {"id_token": token, "password": password}, format="json")
