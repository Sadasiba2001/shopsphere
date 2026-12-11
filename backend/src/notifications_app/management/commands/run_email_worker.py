import os
import signal
import socket
import threading

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from src.notifications_app.services.email_queue_factory import build_dispatcher, build_email_stream
from src.notifications_app.services.email_service import EmailService
from src.notifications_app.services.email_worker import EmailWorker, WorkerConfig
from src.notifications_app.services.retry_policy import RetryPolicy

STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)


class Command(BaseCommand):
    help = "Deliver queued emails from the Upstash Redis stream until stopped."

    def add_arguments(self, parser):
        parser.add_argument("--consumer", default=f"{socket.gethostname()}-{os.getpid()}")
        parser.add_argument("--once", action="store_true", help="Process one batch and exit.")

    def handle(self, *args, **options):
        if not settings.EMAIL_QUEUE_ENABLED:
            raise CommandError("Set EMAIL_QUEUE_ENABLED=True and the Upstash variables to run the email worker.")
        worker = self._build_worker(options["consumer"])
        stop_event = threading.Event()
        if options["once"]:
            worker.run_once(stop_event)
            return
        for stop_signal in STOP_SIGNALS:
            signal.signal(stop_signal, lambda *_: stop_event.set())
        worker.run(stop_event)

    @staticmethod
    def _build_worker(consumer):
        stream = build_email_stream()
        config = WorkerConfig(
            consumer=consumer,
            batch_size=settings.EMAIL_QUEUE_BATCH_SIZE,
            poll_interval_seconds=settings.EMAIL_QUEUE_POLL_INTERVAL,
            claim_idle_ms=settings.EMAIL_QUEUE_CLAIM_IDLE_SECONDS * 1000,
        )
        return EmailWorker(
            stream,
            build_dispatcher(stream),
            EmailService(),
            RetryPolicy(settings.EMAIL_QUEUE_RETRY_DELAYS),
            config,
        )
