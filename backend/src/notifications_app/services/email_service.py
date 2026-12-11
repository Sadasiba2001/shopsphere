import html as html_lib
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from django.conf import settings
from django.utils.html import strip_tags

from src.notifications_app.exceptions import EmailDeliveryError, PermanentEmailError
from src.notifications_app.services.email_senders import get_email_sender

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailResult:
    success: bool
    message_id: str = ""
    error: str = ""
    permanent: bool = False


class EmailService:

    def __init__(self, sender=None):
        self._sender = sender or get_email_sender()

    def send(self, to, subject, html, text=None, event_type=None, idempotency_key=None):
        try:
            message_id = self._sender.send(to, subject, html, text or self._plain_text(html), idempotency_key)
        except EmailDeliveryError as error:
            logger.error("Email %s via %s failed: %s", event_type or "delivery", self._sender.provider, error)
            permanent = isinstance(error, PermanentEmailError)
            return EmailResult(success=False, error=str(error), permanent=permanent)
        return EmailResult(success=True, message_id=message_id or "")

    @staticmethod
    def _plain_text(html):
        text = html_lib.unescape(strip_tags(html))
        return "\n".join(line.strip() for line in text.splitlines() if line.strip())


class BackgroundEmailService:
    _executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="email")

    def __init__(self, email_service_factory=EmailService):
        self._email_service_factory = email_service_factory

    def send(self, to, subject, html, text=None, event_type=None):
        if not settings.EMAIL_SEND_IN_BACKGROUND:
            return self._email_service_factory().send(to, subject, html, text, event_type)
        self._executor.submit(self._deliver, to, subject, html, text, event_type)
        return None

    def _deliver(self, to, subject, html, text, event_type):
        try:
            self._email_service_factory().send(to, subject, html, text, event_type)
        except Exception as error:
            logger.error("Background email could not be sent: %s", type(error).__name__)
