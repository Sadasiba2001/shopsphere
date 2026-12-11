from django.conf import settings
from django.template.loader import render_to_string

from src.notifications_app.brand import APP_NAME
from src.notifications_app.services.email_service import BackgroundEmailService, EmailService

MESSAGE_TEMPLATE = "emails/message.html"


def frontend_link(path):
    return f"{settings.FRONTEND_BASE_URL}{path}"


class TemplatedNotifications:
    email_service_class = EmailService

    def __init__(self, email_service=None):
        self._email_service = email_service

    def _send(self, to, subject, template_name, context, text=None):
        base_context = {"app_name": APP_NAME, "frontend_url": settings.FRONTEND_BASE_URL}
        html = render_to_string(template_name, {**base_context, **context})
        return self._service().send(to, subject, html, text)

    def _service(self):
        if self._email_service is None:
            self._email_service = self.email_service_class()
        return self._email_service


class MessageNotifications(TemplatedNotifications):
    email_service_class = BackgroundEmailService

    def _send_message(self, recipient, subject, paragraphs, action_url, action_label, **details):
        if recipient.is_deleted:
            return None
        context = {
            "first_name": recipient.first_name,
            "paragraphs": paragraphs,
            "action_url": action_url,
            "action_label": action_label,
            **details,
        }
        return self._send(recipient.email, subject, MESSAGE_TEMPLATE, context)
