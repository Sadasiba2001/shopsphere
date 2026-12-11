import logging
import time
from dataclasses import dataclass

from django.db import DatabaseError

from src.notifications_app.exceptions import EmailQueueError
from src.notifications_app.models import EmailOutbox
from src.notifications_app.repositories.email_outbox_repository import EmailOutboxRepository
from src.notifications_app.services.email_service import EmailResult
from src.notifications_app.services.email_stream import MALFORMED_ERROR

logger = logging.getLogger(__name__)

MISSING_OUTBOX_ERROR = "Outbox record not found"


@dataclass(frozen=True)
class WorkerConfig:
    consumer: str
    batch_size: int
    poll_interval_seconds: float
    claim_idle_ms: int


class EmailWorker:

    def __init__(self, stream, dispatcher, email_service, retry_policy, config,
                 repository=EmailOutboxRepository, clock=time.time):
        self._stream = stream
        self._dispatcher = dispatcher
        self._email_service = email_service
        self._retry_policy = retry_policy
        self._config = config
        self._repository = repository
        self._clock = clock
        self._last_full_cycle_ms = None

    def run(self, stop_event):
        self._stream.ensure_group()
        logger.info("Email worker %s started.", self._config.consumer)
        while not stop_event.is_set():
            if not self._run_safely(stop_event):
                stop_event.wait(self._config.poll_interval_seconds)
        logger.info("Email worker %s stopped.", self._config.consumer)

    def run_once(self, stop_event=None):
        if not self._repository.has_outstanding() and not self._recovery_due():
            return False
        self._last_full_cycle_ms = self._now_ms()
        batch = self._config.batch_size
        self._dispatcher.publish_pending(batch)
        self._stream.promote_due(self._now_ms(), batch)
        entries = [
            *self._stream.claim_stale(self._config.consumer, self._config.claim_idle_ms, batch),
            *self._stream.read_new(self._config.consumer, batch),
        ]
        for entry in entries:
            if stop_event is not None and stop_event.is_set():
                break
            self.process(entry)
        return bool(entries)

    def process(self, entry):
        if entry.message is None:
            self._stream.dead_letter(entry.entry_id, [*entry.raw_fields, "last_error", MALFORMED_ERROR])
            logger.error("Moved malformed queue entry %s to the dead-letter stream.", entry.entry_id)
            return
        message = entry.message
        outbox = self._repository.get(message.message_id)
        if outbox is None:
            failed = message.after_failure(message.attempt, MISSING_OUTBOX_ERROR)
            self._stream.dead_letter(entry.entry_id, failed.to_fields())
            logger.error("Email %s has no outbox record; moved to the dead-letter stream.", message.message_id)
            return
        if outbox.status == EmailOutbox.Status.SENT:
            self._stream.ack(entry.entry_id)
            return
        self._deliver(entry, outbox)

    def _deliver(self, entry, outbox):
        message = entry.message
        attempt = message.attempt + 1
        result = self._send(outbox)
        if result.success:
            self._repository.mark_sent(outbox.id, result.message_id, attempt)
            self._stream.ack(entry.entry_id)
            logger.info("Email %s (%s) sent on attempt %s.", outbox.id, outbox.event_type, attempt)
            return
        failed = message.after_failure(attempt, result.error[:255])
        delay = None if result.permanent else self._retry_policy.delay_after(attempt)
        if delay is None:
            self._stream.dead_letter(entry.entry_id, failed.to_fields())
            self._repository.record_failure(outbox.id, attempt, failed.last_error, final=True)
            logger.error("Email %s (%s) moved to the dead-letter stream after attempt %s.",
                         outbox.id, outbox.event_type, attempt)
            return
        self._stream.retry_later(entry.entry_id, failed, self._now_ms() + delay * 1000)
        self._repository.record_failure(outbox.id, attempt, failed.last_error, final=False)
        logger.warning(
            "Email %s (%s) failed attempt %s; retrying in %ss.", outbox.id, outbox.event_type, attempt, delay,
        )

    def _send(self, outbox):
        try:
            return self._email_service.send(
                outbox.recipient,
                outbox.subject,
                outbox.html,
                outbox.text or None,
                event_type=outbox.event_type,
                idempotency_key=outbox.idempotency_key,
            )
        except Exception as error:
            return EmailResult(success=False, error=f"Unexpected delivery error ({type(error).__name__}).")

    def _run_safely(self, stop_event):
        try:
            return self.run_once(stop_event)
        except EmailQueueError as error:
            logger.warning("Email queue is unavailable (%s): %s", type(error).__name__, error)
        except DatabaseError as error:
            logger.warning("Email worker database error (%s).", type(error).__name__)
        except Exception as error:
            logger.error("Email worker cycle failed (%s).", type(error).__name__)
        return False

    def _recovery_due(self):
        last = self._last_full_cycle_ms
        return last is None or self._now_ms() - last >= self._config.claim_idle_ms

    def _now_ms(self):
        return int(self._clock() * 1000)
