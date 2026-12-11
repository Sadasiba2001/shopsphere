import threading
from unittest import mock

import requests
from django.core import mail
from django.db import transaction
from django.test import SimpleTestCase, TestCase

from src.notifications_app.exceptions import EmailQueueUnavailable, InvalidQueueResponse, QueueCommandError
from src.notifications_app.models import EmailOutbox
from src.notifications_app.services.email_service import EmailResult
from src.notifications_app.services.queue_message import QueueMessage
from src.notifications_app.services.queued_email_service import QueuedEmailService
from src.notifications_app.services.retry_policy import RetryPolicy
from src.notifications_app.services.upstash_client import UpstashRestClient
from src.notifications_app.tests.fake_upstash import FakeResponse
from src.notifications_app.tests.queue_helpers import (
    CLAIM_IDLE_SECONDS,
    STREAM,
    UPSTASH_TOKEN,
    EmailQueueTestMixin,
    ScriptedEmailService,
    permanent_failure,
    transient_failure,
)

RECIPIENT = "asha@example.com"
HTML = "<p>Hello Asha</p>"
QUEUE_LOGGER = "src.notifications_app.services.queued_email_service"
WORKER_LOGGER = "src.notifications_app.services.email_worker"


class UpstashRestClientTests(SimpleTestCase):

    def setUp(self):
        self.session = mock.Mock()
        self.client = UpstashRestClient("https://queue.upstash.io/", UPSTASH_TOKEN, 4, self.session)

    def respond(self, body, status_code=200):
        self.session.post.return_value = FakeResponse(body, status_code)

    def test_sends_command_as_json_array_with_bearer_token_and_timeout(self):
        self.respond({"result": "OK"})

        self.assertEqual(self.client.execute("SET", "key", "value"), "OK")

        url = self.session.post.call_args.args[0]
        kwargs = self.session.post.call_args.kwargs
        self.assertEqual(url, "https://queue.upstash.io")
        self.assertEqual(kwargs["json"], ["SET", "key", "value"])
        self.assertEqual(kwargs["headers"], {"Authorization": f"Bearer {UPSTASH_TOKEN}"})
        self.assertEqual(kwargs["timeout"], 4)

    def test_transaction_uses_multi_exec_endpoint(self):
        self.respond([{"result": 1}, {"result": 1}])

        self.assertEqual(self.client.transaction([["XACK", "s", "g", "1-1"], ["XDEL", "s", "1-1"]]), [1, 1])
        self.assertTrue(self.session.post.call_args.args[0].endswith("/multi-exec"))

    def test_redis_error_raises_command_error(self):
        self.respond({"error": "ERR wrong number of arguments"}, 400)

        with self.assertRaises(QueueCommandError):
            self.client.execute("GET")

    def test_network_failure_raises_unavailable_without_token(self):
        self.session.post.side_effect = requests.ConnectionError("refused")

        with self.assertRaises(EmailQueueUnavailable) as raised:
            self.client.execute("XLEN", "s")
        self.assertNotIn(UPSTASH_TOKEN, str(raised.exception))

    def test_timeout_raises_unavailable(self):
        self.session.post.side_effect = requests.Timeout()

        with self.assertRaises(EmailQueueUnavailable):
            self.client.execute("XLEN", "s")

    def test_server_error_and_bad_token_raise_unavailable(self):
        for status_code in (401, 503):
            self.respond({"error": "nope"}, status_code)
            with self.subTest(status_code=status_code), self.assertRaises(EmailQueueUnavailable) as raised:
                self.client.execute("XLEN", "s")
            self.assertNotIn(UPSTASH_TOKEN, str(raised.exception))

    def test_invalid_responses_raise_invalid_response(self):
        cases = (
            FakeResponse(ValueError("not json")),
            FakeResponse(["unexpected"]),
            FakeResponse({"unexpected": True}),
        )
        for response in cases:
            self.session.post.return_value = response
            with self.subTest(response=response), self.assertRaises(InvalidQueueResponse):
                self.client.execute("XLEN", "s")

    def test_batch_with_wrong_length_is_invalid(self):
        self.respond([{"result": 1}])

        with self.assertRaises(InvalidQueueResponse):
            self.client.pipeline([["XLEN", "a"], ["XLEN", "b"]])


class QueueMessageTests(SimpleTestCase):

    def message(self):
        return QueueMessage("id-1", "key-1", "user.welcome", "2026-12-12T10:00:00+00:00", attempt=2)

    def test_round_trips_through_stream_fields_and_json(self):
        message = self.message()

        self.assertEqual(QueueMessage.from_fields(message.to_fields()), message)
        self.assertEqual(QueueMessage.from_json(message.to_json()), message)

    def test_fields_hold_no_recipient_or_content(self):
        fields = self.message().to_fields()

        self.assertEqual(set(fields[::2]), {
            "message_id", "idempotency_key", "event_type", "created_at", "attempt", "correlation_id", "last_error",
        })

    def test_malformed_entries_are_rejected(self):
        for raw in (["message_id"], ["message_id", "id-1"], "not-a-list"):
            with self.subTest(raw=raw), self.assertRaises(InvalidQueueResponse):
                QueueMessage.from_fields(raw)


class RetryPolicyTests(SimpleTestCase):

    def test_delays_follow_configuration_then_stop(self):
        policy = RetryPolicy((5, 30, 120, 600))

        self.assertEqual([policy.delay_after(attempt) for attempt in range(1, 6)], [5, 30, 120, 600, None])
        self.assertEqual(policy.max_attempts, 5)


class EnqueueTests(EmailQueueTestMixin, TestCase):

    def enqueue(self):
        return QueuedEmailService().send(RECIPIENT, "Welcome", HTML, event_type="user.welcome")

    def test_commit_publishes_message_without_personal_data(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.enqueue()

        outbox = EmailOutbox.objects.get()
        self.assertEqual(outbox.status, EmailOutbox.Status.QUEUED)
        self.assertEqual(len(self.stream_entries()), 1)
        fields = self.stream_entries()[0][1]
        message = QueueMessage.from_fields(fields)
        self.assertEqual(message.message_id, str(outbox.id))
        self.assertEqual(message.idempotency_key, outbox.idempotency_key)
        self.assertEqual(message.event_type, "user.welcome")
        for private_value in (RECIPIENT, HTML, "Welcome"):
            self.assertNotIn(private_value, fields)

    def test_nothing_is_published_before_commit(self):
        with self.captureOnCommitCallbacks() as callbacks:
            self.enqueue()

        self.assertEqual(len(callbacks), 1)
        self.assertEqual(self.stream_entries(), [])

    def test_rollback_enqueues_nothing(self):
        with self.captureOnCommitCallbacks(execute=True), self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.enqueue()
                raise RuntimeError("business failure")

        self.assertFalse(EmailOutbox.objects.exists())
        self.assertEqual(self.redis.requests, [])

    def test_redis_failure_after_commit_keeps_email_in_outbox(self):
        self.redis.unavailable = True

        with self.assertLogs(QUEUE_LOGGER, "WARNING") as logs, self.captureOnCommitCallbacks(execute=True):
            self.enqueue()

        self.assertEqual(EmailOutbox.objects.get().status, EmailOutbox.Status.PENDING)
        self.assertNotIn(RECIPIENT, "".join(logs.output))
        self.assertNotIn(UPSTASH_TOKEN, "".join(logs.output))

    def test_worker_publishes_outbox_once_redis_recovers(self):
        self.redis.unavailable = True
        with self.assertLogs(QUEUE_LOGGER, "WARNING"), self.captureOnCommitCallbacks(execute=True):
            self.enqueue()
        self.redis.unavailable = False

        self.run_worker()

        self.assertEqual(EmailOutbox.objects.get().status, EmailOutbox.Status.SENT)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [RECIPIENT])

    def test_republishing_the_same_message_is_deduplicated(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.enqueue()
        outbox = EmailOutbox.objects.get()
        EmailOutbox.objects.filter(id=outbox.id).update(status=EmailOutbox.Status.PENDING)

        self.build_worker()._dispatcher.publish_pending(10)

        self.assertEqual(len(self.stream_entries()), 1)
        self.assertEqual(EmailOutbox.objects.get().status, EmailOutbox.Status.QUEUED)


class WorkerTests(EmailQueueTestMixin, TestCase):

    def enqueue(self, event_type="order.placed"):
        with self.captureOnCommitCallbacks(execute=True):
            QueuedEmailService().send(RECIPIENT, "Your order", HTML, event_type=event_type)
        return EmailOutbox.objects.latest("created_at")

    def pending_count(self):
        return self.redis._cmd_xpending(STREAM, "email-workers")[0]

    def test_successful_delivery_marks_sent_wipes_body_and_acknowledges(self):
        outbox = self.enqueue()
        emails = ScriptedEmailService(EmailResult(success=True, message_id="re_123"))

        self.assertTrue(self.run_worker(emails))

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.SENT)
        self.assertEqual(outbox.provider_message_id, "re_123")
        self.assertEqual((outbox.html, outbox.text), ("", ""))
        self.assertEqual(emails.sent[0]["idempotency_key"], outbox.idempotency_key)
        self.assertEqual(emails.sent[0]["event_type"], "order.placed")
        self.assertEqual(self.stream_entries(), [])
        self.assertEqual(self.pending_count(), 0)

    def test_real_email_service_delivers_existing_html(self):
        self.enqueue()

        self.run_worker()

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Your order")
        self.assertEqual(mail.outbox[0].alternatives[0].content, HTML)

    def test_idle_worker_only_checks_redis_once_per_recovery_interval(self):
        worker = self.build_worker()
        worker._stream.ensure_group()
        self.assertFalse(worker.run_once(threading.Event()))
        self.redis.requests.clear()

        self.redis.advance(CLAIM_IDLE_SECONDS - 1)
        self.assertFalse(worker.run_once(threading.Event()))
        self.assertEqual(self.redis.requests, [])

        self.redis.advance(1)
        worker.run_once(threading.Event())
        self.assertEqual(len(self.redis.commands_sent("XAUTOCLAIM")), 1)

    def test_transient_failure_is_retried_after_delay(self):
        outbox = self.enqueue()
        emails = ScriptedEmailService(transient_failure())

        with self.assertLogs(WORKER_LOGGER, "WARNING"):
            self.run_worker(emails)

        outbox.refresh_from_db()
        self.assertEqual((outbox.status, outbox.attempts), (EmailOutbox.Status.QUEUED, 1))
        self.assertIn("ApplicationError", outbox.last_error)
        self.assertEqual(len(self.redis.sorted_sets[f"{STREAM}:delayed"]), 1)
        self.assertEqual(self.pending_count(), 0)

        self.redis.advance(4)
        self.run_worker(emails)
        self.assertEqual(len(emails.sent), 1)

        self.redis.advance(1)
        self.run_worker(emails)
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.SENT)
        self.assertEqual(outbox.attempts, 2)
        self.assertEqual({email["idempotency_key"] for email in emails.sent}, {outbox.idempotency_key})

    def test_permanent_failure_goes_straight_to_dead_letters(self):
        outbox = self.enqueue()
        emails = ScriptedEmailService(permanent_failure())

        with self.assertLogs(WORKER_LOGGER, "ERROR"):
            self.run_worker(emails)

        outbox.refresh_from_db()
        self.assertEqual((outbox.status, outbox.attempts), (EmailOutbox.Status.FAILED, 1))
        self.assertNotEqual(outbox.html, "")
        dead = self.stream_entries(":dead")
        self.assertEqual(len(dead), 1)
        message = QueueMessage.from_fields(dead[0][1])
        self.assertEqual((message.message_id, message.attempt), (str(outbox.id), 1))
        self.assertEqual(message.idempotency_key, outbox.idempotency_key)
        self.assertIn("ValidationError", message.last_error)
        self.assertEqual(self.stream_entries(), [])

    def test_exhausted_retries_move_to_dead_letters(self):
        outbox = self.enqueue()
        emails = ScriptedEmailService(*[transient_failure()] * 5)

        with self.assertLogs(WORKER_LOGGER, "WARNING"):
            for delay in (0, 5, 30, 120, 600):
                self.redis.advance(delay)
                self.run_worker(emails)

        outbox.refresh_from_db()
        self.assertEqual((outbox.status, outbox.attempts), (EmailOutbox.Status.FAILED, 5))
        self.assertEqual(len(emails.sent), 5)
        self.assertEqual(len(self.stream_entries(":dead")), 1)
        self.assertEqual(self.redis.sorted_sets[f"{STREAM}:delayed"], {})

    def test_unexpected_exception_is_treated_as_transient(self):
        outbox = self.enqueue()

        with self.assertLogs(WORKER_LOGGER, "WARNING"):
            self.run_worker(ScriptedEmailService(RuntimeError("boom")))

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.QUEUED)
        self.assertIn("RuntimeError", outbox.last_error)

    def test_crashed_worker_messages_are_reclaimed(self):
        outbox = self.enqueue()
        crashed = self.build_worker(consumer="worker-crashed")
        crashed._stream.ensure_group()
        crashed._stream.read_new("worker-crashed", 10)
        emails = ScriptedEmailService()

        self.run_worker(emails, consumer="worker-2")
        self.assertEqual(emails.sent, [])

        self.redis.advance(CLAIM_IDLE_SECONDS)
        self.run_worker(emails, consumer="worker-2")

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.SENT)
        self.assertEqual(len(emails.sent), 1)

    def test_crash_after_send_before_ack_is_not_sent_twice(self):
        outbox = self.enqueue()
        emails = ScriptedEmailService()
        worker = self.build_worker(emails)
        worker._stream.ensure_group()
        self.redis.fail_commands = {"XACK"}

        with self.assertLogs(WORKER_LOGGER, "WARNING"):
            worker._run_safely(threading.Event())
        self.redis.fail_commands = set()
        self.redis.advance(CLAIM_IDLE_SECONDS)
        self.run_worker(emails)

        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.SENT)
        self.assertEqual(len(emails.sent), 1)
        self.assertEqual(self.pending_count(), 0)

    def test_crash_before_recording_send_reuses_idempotency_key(self):
        outbox = self.enqueue()
        emails = ScriptedEmailService()
        worker = self.build_worker(emails)
        worker._stream.ensure_group()

        with mock.patch.object(worker._repository, "mark_sent", side_effect=RuntimeError("crash")), \
                self.assertLogs(WORKER_LOGGER, "ERROR"):
            worker._run_safely(threading.Event())
        self.redis.advance(CLAIM_IDLE_SECONDS)
        self.run_worker(emails)

        self.assertEqual([email["idempotency_key"] for email in emails.sent], [outbox.idempotency_key] * 2)
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, EmailOutbox.Status.SENT)

    def test_duplicate_stream_entries_send_once(self):
        outbox = self.enqueue()
        self.redis._cmd_xadd(STREAM, "*", *QueueMessage.for_outbox(outbox).to_fields())
        emails = ScriptedEmailService()

        self.run_worker(emails)

        self.assertEqual(len(emails.sent), 1)
        self.assertEqual(self.stream_entries(), [])

    def test_malformed_entry_is_dead_lettered(self):
        self.enqueue()
        self.redis._cmd_xadd(STREAM, "*", "garbage", "1")

        with self.assertLogs(WORKER_LOGGER, "ERROR"):
            self.run_worker(ScriptedEmailService())

        self.assertEqual(len(self.stream_entries(":dead")), 1)
        self.assertEqual(self.stream_entries(), [])

    def test_missing_outbox_record_is_dead_lettered(self):
        outbox = self.enqueue()
        EmailOutbox.objects.filter(id=outbox.id).delete()
        self.enqueue()

        with self.assertLogs(WORKER_LOGGER, "ERROR"):
            self.run_worker(ScriptedEmailService())

        dead = [QueueMessage.from_fields(fields) for _, fields in self.stream_entries(":dead")]
        self.assertEqual([message.message_id for message in dead], [str(outbox.id)])

    def test_redis_outage_does_not_stop_the_worker(self):
        self.enqueue()
        self.redis.unavailable = True
        worker = self.build_worker()

        with self.assertLogs(WORKER_LOGGER, "WARNING") as logs:
            self.assertFalse(worker._run_safely(threading.Event()))
        self.assertNotIn(UPSTASH_TOKEN, "".join(logs.output))

    def test_run_stops_when_shutdown_is_requested(self):
        worker = self.build_worker()
        stop_event = threading.Event()
        stop_event.set()

        with self.assertLogs(WORKER_LOGGER, "INFO") as logs:
            worker.run(stop_event)

        self.assertIn("stopped", logs.output[-1])

    def test_shutdown_between_messages_leaves_rest_pending(self):
        self.enqueue()
        self.enqueue()
        stop_event = threading.Event()
        emails = ScriptedEmailService()
        emails.send = mock.Mock(side_effect=lambda *args, **kwargs: (stop_event.set(), EmailResult(True))[1])
        worker = self.build_worker(emails)
        worker._stream.ensure_group()

        worker.run_once(stop_event)

        self.assertEqual(emails.send.call_count, 1)
        self.assertEqual(self.pending_count(), 1)
        self.assertEqual(EmailOutbox.objects.filter(status=EmailOutbox.Status.QUEUED).count(), 1)
