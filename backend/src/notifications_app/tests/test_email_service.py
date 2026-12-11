import os
import threading
from concurrent.futures import ThreadPoolExecutor
from smtplib import SMTPException
from unittest import mock

import requests
from django.core import mail
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings
from resend.exceptions import ResendError

from configure.env_config import AppEnvironment, get_app_environment
from src.notifications_app.services.email_senders import DjangoEmailSender, ResendEmailSender, get_email_sender
from src.notifications_app.services.email_service import BackgroundEmailService, EmailService

TEST_API_KEY = "re_test_key_not_real"
SENDER = "ShopSphere <no-reply@example.com>"
RECIPIENT = "asha@example.com"
HTML = "<p>Hi &amp; welcome</p>"
RESEND_SEND = "src.notifications_app.services.email_senders.resend.Emails.send"
RESEND_HTTP_REQUEST = "resend.http_client_requests.requests.request"
DJANGO_SEND = "src.notifications_app.services.email_senders.EmailMultiAlternatives.send"
SERVICE_LOGGER = "src.notifications_app.services.email_service"


def send_email(**overrides):
    return EmailService().send(**{"to": RECIPIENT, "subject": "Hello", "html": HTML, **overrides})


@override_settings(APP_ENV="PROD", RESEND_API_KEY=TEST_API_KEY, DEFAULT_FROM_EMAIL=SENDER)
class ResendEmailServiceTests(SimpleTestCase):

    @mock.patch(RESEND_SEND, return_value={"id": "email_123"})
    def test_successful_send_returns_message_id(self, resend_send):
        result = send_email(text="Hi")

        self.assertTrue(result.success)
        self.assertEqual(result.message_id, "email_123")
        resend_send.assert_called_once_with({
            "from": SENDER,
            "to": [RECIPIENT],
            "subject": "Hello",
            "html": HTML,
            "text": "Hi",
        })

    @mock.patch(RESEND_SEND, return_value={"id": "email_123"})
    def test_plain_text_is_derived_from_html_when_missing(self, resend_send):
        send_email()

        self.assertEqual(resend_send.call_args.args[0]["text"], "Hi & welcome")

    def test_api_error_returns_failure_without_leaking_secrets(self):
        api_error = ResendError(422, "validation_error", f"Invalid recipient {RECIPIENT}", "")
        with mock.patch(RESEND_SEND, side_effect=api_error), self.assertLogs(SERVICE_LOGGER, "ERROR") as logs:
            result = send_email()

        self.assertFalse(result.success)
        self.assertIn("ResendError", result.error)
        logged = "".join(logs.output)
        for secret in (TEST_API_KEY, RECIPIENT, HTML):
            self.assertNotIn(secret, logged)
            self.assertNotIn(secret, result.error)

    @mock.patch(RESEND_SEND, return_value={"id": "email_123"})
    def test_idempotency_key_is_passed_to_resend(self, resend_send):
        send_email(idempotency_key="key-1")

        self.assertEqual(resend_send.call_args.args[1], {"idempotency_key": "key-1"})

    def test_client_errors_are_permanent_and_server_errors_are_not(self):
        cases = ((422, True), (403, True), (429, False), (409, False), (500, False))
        for code, permanent in cases:
            api_error = ResendError(code, "error", "failure", "")
            with self.subTest(code=code), mock.patch(RESEND_SEND, side_effect=api_error), \
                    self.assertLogs(SERVICE_LOGGER, "ERROR"):
                self.assertEqual(send_email().permanent, permanent)

    @override_settings(RESEND_TIMEOUT=7)
    def test_network_failure_returns_failure(self):
        with mock.patch(RESEND_HTTP_REQUEST, side_effect=requests.ConnectionError("unreachable")) as request, \
                self.assertLogs(SERVICE_LOGGER, "ERROR"):
            result = send_email()

        request.assert_called_once()
        self.assertEqual(request.call_args.kwargs["timeout"], 7)
        self.assertFalse(result.success)
        self.assertEqual(result.message_id, "")

    @override_settings(RESEND_API_KEY="")
    def test_missing_api_key_skips_resend(self):
        with mock.patch(RESEND_SEND) as resend_send, self.assertLogs(SERVICE_LOGGER, "ERROR"):
            result = send_email()

        self.assertFalse(result.success)
        self.assertIn("RESEND_API_KEY", result.error)
        resend_send.assert_not_called()

    @override_settings(DEFAULT_FROM_EMAIL="")
    def test_missing_sender_skips_resend(self):
        with mock.patch(RESEND_SEND) as resend_send, self.assertLogs(SERVICE_LOGGER, "ERROR"):
            result = send_email()

        self.assertFalse(result.success)
        self.assertIn("DEFAULT_FROM_EMAIL", result.error)
        resend_send.assert_not_called()


@override_settings(APP_ENV="DEV", DEFAULT_FROM_EMAIL=SENDER)
class DjangoEmailServiceTests(SimpleTestCase):

    def test_sends_html_with_plain_text_through_django_mail(self):
        result = send_email(text="Hi")

        self.assertTrue(result.success)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [RECIPIENT])
        self.assertEqual(message.from_email, SENDER)
        self.assertEqual(message.body, "Hi")
        self.assertEqual(message.alternatives[0].content, HTML)
        self.assertEqual(message.alternatives[0].mimetype, "text/html")

    def test_smtp_failure_returns_failure(self):
        with mock.patch(DJANGO_SEND, side_effect=SMTPException), self.assertLogs(SERVICE_LOGGER, "ERROR"):
            result = send_email()

        self.assertFalse(result.success)

    @override_settings(DEFAULT_FROM_EMAIL="")
    def test_missing_sender_returns_failure(self):
        with self.assertLogs(SERVICE_LOGGER, "ERROR"):
            result = send_email()

        self.assertFalse(result.success)
        self.assertEqual(len(mail.outbox), 0)

    def test_never_calls_resend(self):
        with mock.patch(RESEND_SEND) as resend_send:
            send_email()

        resend_send.assert_not_called()


class EmailEnvironmentTests(SimpleTestCase):

    def test_dev_uses_django_mail(self):
        with override_settings(APP_ENV="DEV"):
            self.assertIsInstance(get_email_sender(), DjangoEmailSender)

    def test_prod_uses_resend(self):
        with override_settings(APP_ENV="PROD"):
            self.assertIsInstance(get_email_sender(), ResendEmailSender)

    def test_app_env_defaults_to_dev(self):
        with mock.patch.dict(os.environ, {"APP_ENV": ""}):
            self.assertEqual(get_app_environment(), AppEnvironment.DEV)

    def test_app_env_is_case_insensitive(self):
        with mock.patch.dict(os.environ, {"APP_ENV": "prod"}):
            self.assertEqual(get_app_environment(), AppEnvironment.PROD)

    def test_invalid_app_env_is_rejected(self):
        with mock.patch.dict(os.environ, {"APP_ENV": "STAGING"}), self.assertRaises(ImproperlyConfigured):
            get_app_environment()


class BackgroundEmailServiceTests(SimpleTestCase):

    def setUp(self):
        self.delivered = []
        service = mock.Mock()
        service.send.side_effect = lambda *message: self.delivered.append((threading.current_thread().name, message))
        self.service = BackgroundEmailService(lambda: service)
        self.wrapped = service

    @override_settings(EMAIL_SEND_IN_BACKGROUND=False)
    def test_sends_inline_by_default_in_dev(self):
        self.service.send("asha@example.com", "Hello", "<p>Hi</p>")

        self.assertEqual(self.delivered[0][0], threading.current_thread().name)

    @override_settings(EMAIL_SEND_IN_BACKGROUND=True)
    def test_sends_outside_the_request_thread(self):
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="email-test") as executor, \
                mock.patch.object(BackgroundEmailService, "_executor", executor):
            self.service.send("asha@example.com", "Hello", "<p>Hi</p>")

        self.assertTrue(self.delivered[0][0].startswith("email-test"))

    @override_settings(EMAIL_SEND_IN_BACKGROUND=True)
    def test_background_failure_is_logged_without_details(self):
        self.wrapped.send.side_effect = RuntimeError("secret detail")

        with self.assertLogs("src.notifications_app.services.email_service", "ERROR") as logs:
            with ThreadPoolExecutor(max_workers=1) as executor, \
                    mock.patch.object(BackgroundEmailService, "_executor", executor):
                self.service.send("asha@example.com", "Hello", "<p>Hi</p>")

        self.assertNotIn("secret detail", "".join(logs.output))
