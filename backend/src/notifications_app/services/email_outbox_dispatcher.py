from django.db import transaction

from src.notifications_app.repositories.email_outbox_repository import EmailOutboxRepository
from src.notifications_app.services.queue_message import QueueMessage


class EmailOutboxDispatcher:

    def __init__(self, stream, repository=EmailOutboxRepository):
        self._stream = stream
        self._repository = repository

    def publish(self, message_id):
        with transaction.atomic():
            outbox = self._repository.lock_pending(message_id)
            if outbox is not None:
                self._publish(outbox)

    def publish_pending(self, limit):
        with transaction.atomic():
            pending = self._repository.lock_pending_batch(limit)
            for outbox in pending:
                self._publish(outbox)
        return len(pending)

    def _publish(self, outbox):
        self._stream.publish(QueueMessage.for_outbox(outbox))
        self._repository.mark_queued(outbox.id)
