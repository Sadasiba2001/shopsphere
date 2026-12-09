import html as html_lib
import logging
from dataclasses import dataclass

from django.utils.html import strip_tags

from src.notifications_app.exceptions import EmailDeliveryError
from src.notifications_app.services.email_senders import get_email_sender

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailResult:
    success: bool
    message_id: str = ""
    error: str = ""


class EmailService:

    def __init__(self, sender=None):
        self._sender = sender or get_email_sender()

    def send(self, to, subject, html, text=None):
        try:
            message_id = self._sender.send(to, subject, html, text or self._plain_text(html))
        except EmailDeliveryError as error:
            logger.error("Email delivery via %s failed: %s", self._sender.provider, error)
            return EmailResult(success=False, error=str(error))
        return EmailResult(success=True, message_id=message_id or "")

    @staticmethod
    def _plain_text(html):
        text = html_lib.unescape(strip_tags(html))
        return "\n".join(line.strip() for line in text.splitlines() if line.strip())
