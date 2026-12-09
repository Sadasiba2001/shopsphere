from django.conf import settings
from django.template.loader import render_to_string

from src.notifications_app.services.email_service import EmailService

WELCOME_SUBJECT = "Welcome to ShopSphere"
PASSWORD_RESET_SUBJECT = "Reset your ShopSphere password"
SHOP_APPROVED_SUBJECT = "Your ShopSphere shop has been approved"
SHOP_REJECTED_SUBJECT = "Update needed for your ShopSphere shop"


class EmailNotifications:

    def __init__(self, email_service=None):
        self._email_service = email_service

    def send_welcome(self, user):
        context = {"first_name": user.first_name, "is_seller": user.role == user.Role.SELLER}
        return self._send(user.email, WELCOME_SUBJECT, "emails/welcome.html", context)

    def send_password_reset(self, user, reset_link, valid_minutes):
        text = (
            f"Hello {user.first_name},\n\n"
            f"Use the link below to reset your ShopSphere password. "
            f"It expires in {valid_minutes} minutes.\n\n"
            f"{reset_link}\n\n"
            f"If you did not request a password reset, you can ignore this email."
        )
        context = {"first_name": user.first_name, "reset_link": reset_link, "valid_minutes": valid_minutes}
        return self._send(user.email, PASSWORD_RESET_SUBJECT, "emails/password_reset.html", context, text)

    def send_shop_approved(self, shop):
        context = {"first_name": shop.owner.first_name, "shop_name": shop.name}
        return self._send(shop.owner.email, SHOP_APPROVED_SUBJECT, "emails/shop_approved.html", context)

    def send_shop_rejected(self, shop):
        context = {
            "first_name": shop.owner.first_name,
            "shop_name": shop.name,
            "rejection_reason": shop.rejection_reason,
        }
        return self._send(shop.owner.email, SHOP_REJECTED_SUBJECT, "emails/shop_rejected.html", context)

    def _send(self, to, subject, template_name, context, text=None):
        html = render_to_string(template_name, {"frontend_url": settings.FRONTEND_BASE_URL, **context})
        return self._service().send(to, subject, html, text)

    def _service(self):
        if self._email_service is None:
            self._email_service = EmailService()
        return self._email_service
