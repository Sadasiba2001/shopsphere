from abc import ABC, abstractmethod
from smtplib import SMTPException

import resend
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from resend.exceptions import NoContentError, ResendError

from configure.env_config import AppEnvironment
from src.notifications_app.exceptions import EmailConfigurationError, EmailDeliveryError


class EmailSender(ABC):
    provider = None

    def send(self, to, subject, html, text):
        return self._deliver(self._from_email(), to, subject, html, text)

    @abstractmethod
    def _deliver(self, from_email, to, subject, html, text):
        raise NotImplementedError

    @staticmethod
    def _from_email():
        if not settings.DEFAULT_FROM_EMAIL:
            raise EmailConfigurationError("DEFAULT_FROM_EMAIL is not configured.")
        return settings.DEFAULT_FROM_EMAIL


class DjangoEmailSender(EmailSender):
    provider = "django"

    def _deliver(self, from_email, to, subject, html, text):
        message = EmailMultiAlternatives(subject=subject, body=text, from_email=from_email, to=[to])
        message.attach_alternative(html, "text/html")
        try:
            message.send()
        except (SMTPException, OSError) as error:
            raise EmailDeliveryError(f"Django mail delivery failed ({type(error).__name__}).") from error
        return ""


class ResendEmailSender(EmailSender):
    provider = "resend"

    def _deliver(self, from_email, to, subject, html, text):
        if not settings.RESEND_API_KEY:
            raise EmailConfigurationError("RESEND_API_KEY is not configured.")
        resend.api_key = settings.RESEND_API_KEY
        resend.default_http_client = resend.RequestsClient(timeout=settings.RESEND_TIMEOUT)
        params = {"from": from_email, "to": [to], "subject": subject, "html": html, "text": text}
        try:
            response = resend.Emails.send(params)
        except (ResendError, NoContentError) as error:
            raise EmailDeliveryError(f"Resend delivery failed ({type(error).__name__}).") from error
        return response.get("id", "")


SENDERS_BY_ENVIRONMENT = {
    AppEnvironment.DEV: DjangoEmailSender,
    AppEnvironment.PROD: ResendEmailSender,
}


def get_email_sender():
    return SENDERS_BY_ENVIRONMENT[settings.APP_ENV]()
