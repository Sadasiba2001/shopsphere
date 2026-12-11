from unittest import mock

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.throttling import ScopedRateThrottle

from src.users_app.exceptions import EmailAlreadyRegistered, SellerPhoneRequired
from src.users_app.models import User
from src.users_app.services.registration.base import Registration
from src.users_app.services.registration.customer_registration import CustomerRegistration
from src.users_app.services.registration.seller_registration import SellerRegistration
from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase

ACCOUNT_DATA = {"email": "nisha@example.com", "password": STRONG_PASSWORD, "first_name": "Nisha", "phone": "9876543210"}


class FakeUserRepository:

    def __init__(self, existing_emails=()):
        self.existing_emails = set(existing_emails)
        self.created = []

    def email_exists(self, email):
        return email in self.existing_emails

    def create_user(self, role, **data):
        self.created.append((role, data))
        return User(role=role, **{key: value for key, value in data.items() if key != "password"})


class RegistrationContractTests(TestCase):

    def test_abstract_registration_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            Registration()

    def test_concrete_registrations_assign_their_own_role(self):
        for registration_class, expected_role in (
            (CustomerRegistration, User.Role.CUSTOMER),
            (SellerRegistration, User.Role.SELLER),
        ):
            with self.subTest(registration=registration_class.__name__):
                repository = FakeUserRepository()

                user = registration_class(user_repository=repository).register(dict(ACCOUNT_DATA))

                self.assertIsInstance(user, User)
                self.assertEqual(user.role, expected_role)
                self.assertEqual(repository.created[0][0], expected_role)

    def test_existing_email_is_rejected_for_every_registration_type(self):
        for registration_class in (CustomerRegistration, SellerRegistration):
            with self.subTest(registration=registration_class.__name__):
                repository = FakeUserRepository(existing_emails={ACCOUNT_DATA["email"]})

                with self.assertRaises(EmailAlreadyRegistered):
                    registration_class(user_repository=repository).register(dict(ACCOUNT_DATA))

                self.assertEqual(repository.created, [])

    def test_seller_registration_requires_phone(self):
        repository = FakeUserRepository()

        with self.assertRaises(SellerPhoneRequired):
            SellerRegistration(user_repository=repository).register({**ACCOUNT_DATA, "phone": ""})

        self.assertEqual(repository.created, [])


class RegistrationRaceConditionTests(TestCase):

    def test_concurrent_duplicate_insert_maps_to_email_already_registered(self):
        repository = mock.Mock()
        repository.email_exists.side_effect = [False, True]
        repository.create_user.side_effect = IntegrityError("duplicate email")

        with self.assertRaises(EmailAlreadyRegistered):
            CustomerRegistration(user_repository=repository).register(dict(ACCOUNT_DATA))

    def test_unrelated_integrity_error_is_not_hidden(self):
        repository = mock.Mock()
        repository.email_exists.return_value = False
        repository.create_user.side_effect = IntegrityError("other constraint")

        with self.assertRaises(IntegrityError):
            CustomerRegistration(user_repository=repository).register(dict(ACCOUNT_DATA))


class AuthenticationThrottleTests(ApiTestCase):

    def test_login_attempts_are_throttled(self):
        login_url = reverse("users:login")
        credentials = {"email": "nobody@example.com", "password": "wrong-password"}

        with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"login": "2/minute"}):
            statuses = [self.client.post(login_url, credentials, format="json").status_code for _ in range(3)]
            throttled = self.client.post(login_url, credentials, format="json")

        self.assertEqual(statuses[:2], [status.HTTP_401_UNAUTHORIZED, status.HTTP_401_UNAUTHORIZED])
        self.assertEqual(throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertFalse(throttled.data["success"])
