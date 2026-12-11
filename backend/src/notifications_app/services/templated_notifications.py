from django.conf import settings
from django.template.loader import render_to_string

from src.notifications_app.brand import APP_NAME
from src.notifications_app.services.email_service import BackgroundEmailService, EmailService
from src.notifications_app.services.queued_email_service import QueuedEmailService

MESSAGE_TEMPLATE = "emails/message.html"


def frontend_link(path):
    return f"{settings.FRONTEND_BASE_URL}{path}"


class TemplatedNotifications:
    email_service_class = EmailService

    def __init__(self, email_service=None):
        self._email_service = email_service

    def _send(self, event_type, to, subject, template_name, context, text=None):
        base_context = {"app_name": APP_NAME, "frontend_url": settings.FRONTEND_BASE_URL}
        html = render_to_string(template_name, {**base_context, **context})
        return self._service().send(to, subject, html, text, event_type=event_type)

    def _service(self):
        if self._email_service is None:
            service_class = QueuedEmailService if settings.EMAIL_QUEUE_ENABLED else self.email_service_class
            self._email_service = service_class()
        return self._email_service


class MessageNotifications(TemplatedNotifications):
    email_service_class = BackgroundEmailService

    def _send_message(self, event_type, recipient, subject, paragraphs, action_url, action_label, **details):
        if recipient.is_deleted:
            return None
        context = {
            "first_name": recipient.first_name,
            "paragraphs": paragraphs,
            "action_url": action_url,
            "action_label": action_label,
            **details,
        }
        return self._send(event_type, recipient.email, subject, MESSAGE_TEMPLATE, context)
