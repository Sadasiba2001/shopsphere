import logging
from dataclasses import dataclass

from django.conf import settings

from src.notifications_app.exceptions import EmailQueueDisabled, EmailQueueError, EmailQueueNotReachable
from src.notifications_app.repositories.email_outbox_repository import EmailOutboxRepository
from src.notifications_app.services.email_queue_factory import build_email_stream
from src.notifications_app.services.email_stream import MALFORMED_ERROR

logger = logging.getLogger(__name__)

DEAD_LETTER_SCAN_LIMIT = 1000


@dataclass(frozen=True)
class EmailQueueStatus:
    enabled: bool
    outbox: dict
    redis_available: bool
    redis: object = None


@dataclass(frozen=True)
class DeadLetter:
    entry_id: str
    message_id: str
    event_type: str
    attempts: int
    last_error: str
    created_at: str


class EmailQueueAdminService:

    def __init__(self, repository=EmailOutboxRepository, stream_factory=build_email_stream):
        self._repository = repository
        self._stream_factory = stream_factory

    def status(self):
        outbox = self._repository.status_counts()
        if not settings.EMAIL_QUEUE_ENABLED:
            return EmailQueueStatus(enabled=False, outbox=outbox, redis_available=False)
        try:
            redis = self._stream_factory().stats()
        except EmailQueueError as error:
            logger.warning("Email queue stats are unavailable (%s).", type(error).__name__)
            return EmailQueueStatus(enabled=True, outbox=outbox, redis_available=False)
        return EmailQueueStatus(enabled=True, outbox=outbox, redis_available=True, redis=redis)

    def dead_letters(self, limit):
        entries = self._with_queue(lambda stream: stream.dead_letters(limit))
        return [self._dead_letter(entry) for entry in entries]

    def requeue(self, message_ids=None):
        return self._with_queue(lambda stream: self._requeue(stream, message_ids))

    def _with_queue(self, operation):
        if not settings.EMAIL_QUEUE_ENABLED:
            raise EmailQueueDisabled()
        try:
            return operation(self._stream_factory())
        except EmailQueueError as error:
            logger.warning("Email queue operation failed (%s).", type(error).__name__)
            raise EmailQueueNotReachable() from error

    def _requeue(self, stream, message_ids):
        dead_entries = self._dead_entries_by_message(stream)
        requeued = []
        for outbox in self._repository.list_failed(message_ids):
            stream.forget(outbox.idempotency_key)
            if self._repository.mark_pending_again(outbox.id):
                requeued.append(str(outbox.id))
            for entry_id in dead_entries.get(str(outbox.id), ()):
                stream.remove_dead_letter(entry_id)
        return requeued

    @staticmethod
    def _dead_entries_by_message(stream):
        entries = {}
        for entry in stream.dead_letters(DEAD_LETTER_SCAN_LIMIT):
            if entry.message is not None:
                entries.setdefault(entry.message.message_id, []).append(entry.entry_id)
        return entries

    @staticmethod
    def _dead_letter(entry):
        message = entry.message
        if message is None:
            return DeadLetter(entry.entry_id, "", "", 0, MALFORMED_ERROR, "")
        return DeadLetter(
            entry_id=entry.entry_id,
            message_id=message.message_id,
            event_type=message.event_type,
            attempts=message.attempt,
            last_error=message.last_error,
            created_at=message.created_at,
        )
