import threading
from unittest import mock

from django.test import override_settings

from src.notifications_app.services.email_queue_factory import build_dispatcher, build_email_stream
from src.notifications_app.services.email_service import EmailResult, EmailService
from src.notifications_app.services.email_worker import EmailWorker, WorkerConfig
from src.notifications_app.services.retry_policy import RetryPolicy
from src.notifications_app.tests.fake_upstash import FakeUpstash

UPSTASH_TOKEN = "upstash-token-not-real"
STREAM = "test:emails"
RETRY_DELAYS = (5, 30, 120, 600)
CLAIM_IDLE_SECONDS = 300

QUEUE_SETTINGS = {
    "EMAIL_QUEUE_ENABLED": True,
    "UPSTASH_REDIS_REST_URL": "https://fake-queue.upstash.io",
    "UPSTASH_REDIS_REST_TOKEN": UPSTASH_TOKEN,
    "EMAIL_QUEUE_STREAM": STREAM,
    "EMAIL_QUEUE_GROUP": "email-workers",
    "EMAIL_QUEUE_REQUEST_TIMEOUT": 3,
    "EMAIL_QUEUE_DEDUP_TTL_SECONDS": 3600,
    "APP_ENV": "DEV",
}


class ScriptedEmailService:

    def __init__(self, *results):
        self.results = list(results)
        self.sent = []

    def send(self, to, subject, html, text=None, event_type=None, idempotency_key=None):
        self.sent.append({"to": to, "subject": subject, "event_type": event_type, "idempotency_key": idempotency_key})
        result = self.results.pop(0) if self.results else EmailResult(success=True, message_id="re_1")
        if isinstance(result, Exception):
            raise result
        return result


def transient_failure():
    return EmailResult(success=False, error="Resend delivery failed (ApplicationError).")


def permanent_failure():
    return EmailResult(success=False, error="Resend delivery failed (ValidationError).", permanent=True)


class EmailQueueTestMixin:

    def setUp(self):
        super().setUp()
        overrides = override_settings(**QUEUE_SETTINGS)
        overrides.enable()
        self.addCleanup(overrides.disable)
        self.redis = FakeUpstash()
        session = mock.patch("src.notifications_app.services.upstash_client.requests.Session", return_value=self.redis)
        session.start()
        self.addCleanup(session.stop)

    def build_worker(self, email_service=None, consumer="worker-1"):
        stream = build_email_stream()
        config = WorkerConfig(
            consumer=consumer,
            batch_size=10,
            poll_interval_seconds=0,
            claim_idle_ms=CLAIM_IDLE_SECONDS * 1000,
        )
        return EmailWorker(
            stream,
            build_dispatcher(stream),
            email_service or EmailService(),
            RetryPolicy(RETRY_DELAYS),
            config,
            clock=lambda: self.redis.now_ms / 1000,
        )

    def run_worker(self, email_service=None, consumer="worker-1"):
        worker = self.build_worker(email_service, consumer)
        worker._stream.ensure_group()
        return worker.run_once(threading.Event())

    def stream_entries(self, suffix=""):
        return self.redis.streams.get(STREAM + suffix, [])
