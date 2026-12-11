from smtplib import SMTPException
from unittest import mock

from django.core import mail
from django.test import override_settings
from rest_framework import status

from src.notifications_app.services.email_notifications import WELCOME_SUBJECT
from src.users_app.models import User
from src.users_app.tests.helpers import ApiTestCase
from src.users_app.tests.test_registration import CUSTOMER_URL, SELLER_URL, registration_payload

DJANGO_SEND = "src.notifications_app.services.email_senders.EmailMultiAlternatives.send"
SEND_WELCOME = "src.notifications_app.services.email_notifications.EmailNotifications.send_welcome"


@override_settings(APP_ENV="DEV")
class RegistrationWelcomeEmailTests(ApiTestCase):

    def register(self, url, payload):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, payload, format="json")

    def test_customer_registration_sends_welcome_email(self):
        response = self.register(CUSTOMER_URL, registration_payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["asha@example.com"])
        self.assertEqual(mail.outbox[0].subject, WELCOME_SUBJECT)

    def test_seller_registration_sends_welcome_email(self):
        response = self.register(SELLER_URL, registration_payload(email="ravi@example.com"))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ravi@example.com"])
        self.assertIn("set up your shop", mail.outbox[0].alternatives[0].content)

    def test_welcome_email_waits_for_commit(self):
        with self.captureOnCommitCallbacks() as callbacks:
            self.client.post(CUSTOMER_URL, registration_payload(), format="json")

        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(len(callbacks), 1)

    def test_failed_registration_sends_no_email(self):
        self.register(SELLER_URL, registration_payload(phone=""))

        self.assertEqual(len(mail.outbox), 0)

    def test_delivery_failure_does_not_break_registration(self):
        with mock.patch(DJANGO_SEND, side_effect=SMTPException), \
                self.assertLogs("src.notifications_app.services.email_service", "ERROR"):
            response = self.register(CUSTOMER_URL, registration_payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="asha@example.com").exists())

    def test_unexpected_notification_error_does_not_break_registration(self):
        with mock.patch(SEND_WELCOME, side_effect=RuntimeError), self.assertLogs("django.test", "ERROR"):
            response = self.register(SELLER_URL, registration_payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="asha@example.com", role=User.Role.SELLER).exists())
