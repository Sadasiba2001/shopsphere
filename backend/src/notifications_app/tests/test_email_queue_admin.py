from io import StringIO

from django.core import mail
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.urls import reverse
from rest_framework import status

from src.notifications_app.models import EmailOutbox
from src.notifications_app.services.queued_email_service import QueuedEmailService
from src.notifications_app.tests.queue_helpers import (
    STREAM,
    UPSTASH_TOKEN,
    EmailQueueTestMixin,
    ScriptedEmailService,
    permanent_failure,
)
from src.users_app.models import User
from src.users_app.tests.helpers import ApiTestCase, create_user

STATUS_URL = reverse("notifications:admin-email-queue")
DEAD_LETTERS_URL = reverse("notifications:admin-dead-letters")
RECIPIENT = "asha@example.com"
WORKER_LOGGER = "src.notifications_app.services.email_worker"


class EmailQueueAdminTests(EmailQueueTestMixin, ApiTestCase):

    def setUp(self):
        super().setUp()
        self.admin = create_user("admin@example.com", role=User.Role.ADMIN, is_staff=True)
        self.customer = create_user("customer@example.com")

    def dead_letter_one(self):
        with self.captureOnCommitCallbacks(execute=True):
            QueuedEmailService().send(RECIPIENT, "Hello", "<p>Hi</p>", event_type="user.welcome")
        with self.assertLogs(WORKER_LOGGER, "ERROR"):
            self.run_worker(ScriptedEmailService(permanent_failure()))
        return EmailOutbox.objects.get()

    def test_status_requires_admin(self):
        self.authenticate(self.customer)

        self.assertEqual(self.client.get(STATUS_URL).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(DEAD_LETTERS_URL).status_code, status.HTTP_403_FORBIDDEN)

    def test_status_reports_outbox_and_redis_counts(self):
        self.dead_letter_one()
        self.authenticate(self.admin)

        queue = self.client.get(STATUS_URL).data["data"]["queue"]

        self.assertTrue(queue["enabled"])
        self.assertTrue(queue["redis_available"])
        self.assertEqual(queue["outbox"]["failed"], 1)
        self.assertEqual(queue["redis"], {"stream_length": 0, "pending": 0, "scheduled_retries": 0, "dead_letters": 1})

    def test_status_reports_unavailable_redis(self):
        self.redis.unavailable = True
        self.authenticate(self.admin)

        with self.assertLogs("src.notifications_app.services.email_queue_admin_service", "WARNING"):
            queue = self.client.get(STATUS_URL).data["data"]["queue"]

        self.assertFalse(queue["redis_available"])
        self.assertIsNone(queue["redis"])

    def test_dead_letters_hide_recipient_and_content(self):
        outbox = self.dead_letter_one()
        self.authenticate(self.admin)

        response = self.client.get(DEAD_LETTERS_URL)

        letter = response.data["data"]["dead_letters"][0]
        self.assertEqual(letter["message_id"], str(outbox.id))
        self.assertEqual(letter["attempts"], 1)
        self.assertIn("ValidationError", letter["last_error"])
        for private_value in (RECIPIENT, "Hello", "<p>Hi</p>", UPSTASH_TOKEN):
            self.assertNotIn(private_value, str(response.data))

    def test_dead_letters_return_503_when_redis_is_down(self):
        self.redis.unavailable = True
        self.authenticate(self.admin)

        with self.assertLogs("src.notifications_app.services.email_queue_admin_service", "WARNING"):
            response = self.client.get(DEAD_LETTERS_URL)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    def test_requeue_command_sends_failed_email_again(self):
        outbox = self.dead_letter_one()

        output = StringIO()
        call_command("email_queue", "requeue", str(outbox.id), stdout=output)
        self.run_worker()

        self.assertIn("Requeued 1", output.getvalue())
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.SENT)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.redis.streams[f"{STREAM}:dead"], [])

    def test_requeue_without_target_is_rejected(self):
        with self.assertRaises(CommandError):
            call_command("email_queue", "requeue")

    def test_status_command_prints_counts(self):
        self.dead_letter_one()
        output = StringIO()

        call_command("email_queue", "status", stdout=output)

        self.assertIn("Outbox failed: 1", output.getvalue())
        self.assertIn("Redis dead_letters: 1", output.getvalue())


@override_settings(EMAIL_QUEUE_ENABLED=False)
class EmailQueueDisabledTests(ApiTestCase):

    def test_status_shows_queue_disabled(self):
        self.authenticate(create_user("admin@example.com", role=User.Role.ADMIN, is_staff=True))

        queue = self.client.get(STATUS_URL).data["data"]["queue"]

        self.assertFalse(queue["enabled"])
        self.assertIsNone(queue["redis"])

    def test_worker_refuses_to_start(self):
        with self.assertRaises(CommandError):
            call_command("run_email_worker", "--once")
