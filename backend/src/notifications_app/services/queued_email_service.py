import logging

from django.db import transaction

from src.notifications_app.exceptions import EmailQueueError
from src.notifications_app.repositories.email_outbox_repository import EmailOutboxRepository
from src.notifications_app.services.email_queue_factory import build_dispatcher

logger = logging.getLogger(__name__)

DEFAULT_EVENT_TYPE = "email"


class QueuedEmailService:

    def __init__(self, repository=EmailOutboxRepository, dispatcher_factory=build_dispatcher):
        self._repository = repository
        self._dispatcher_factory = dispatcher_factory

    def send(self, to, subject, html, text=None, event_type=None, correlation_id=""):
        outbox = self._repository.create(
            event_type=event_type or DEFAULT_EVENT_TYPE,
            recipient=to,
            subject=subject,
            html=html,
            text=text or "",
            correlation_id=correlation_id,
        )
        transaction.on_commit(lambda: self._publish(outbox.id), robust=True)
        return None

    def _publish(self, message_id):
        try:
            self._dispatcher_factory().publish(message_id)
        except EmailQueueError as error:
            logger.warning(
                "Email %s stays in the outbox until the worker queues it (%s).",
                message_id,
                type(error).__name__,
            )
