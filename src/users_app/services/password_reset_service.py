import logging
from smtplib import SMTPException
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from src.users_app.exceptions import InvalidPasswordResetLink, WeakPassword
from src.users_app.password_policy import collect_password_errors
from src.users_app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)

RESET_EMAIL_SUBJECT = "Reset your ShopSphere password"


class PasswordResetService:

    def __init__(self, user_repository=UserRepository, token_generator=default_token_generator):
        self._user_repository = user_repository
        self._token_generator = token_generator

    def request_reset(self, email):
        user = self._user_repository.get_active_by_email(email)
        if user is None or not user.has_usable_password():
            return
        self._send_reset_email(user)

    def reset_password(self, uid, token, new_password):
        user = self._find_user_by_uid(uid)
        if user is None or not self._token_generator.check_token(user, token):
            raise InvalidPasswordResetLink()

        password_errors = collect_password_errors(new_password, user)
        if password_errors:
            raise WeakPassword(password_errors)

        self._user_repository.set_password(user, new_password)

    def _find_user_by_uid(self, uid):
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            return self._user_repository.get_active_by_id(user_id)
        except (TypeError, ValueError, OverflowError, ValidationError):
            return None

    def _send_reset_email(self, user):
        query = urlencode({
            "uid": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": self._token_generator.make_token(user),
        })
        reset_link = f"{settings.PASSWORD_RESET_FRONTEND_URL}?{query}"
        valid_minutes = settings.PASSWORD_RESET_TIMEOUT // 60
        message = (
            f"Hello {user.first_name},\n\n"
            f"Use the link below to reset your ShopSphere password. "
            f"It expires in {valid_minutes} minutes.\n\n"
            f"{reset_link}\n\n"
            f"If you did not request a password reset, you can ignore this email."
        )
        try:
            send_mail(RESET_EMAIL_SUBJECT, message, settings.DEFAULT_FROM_EMAIL, [user.email])
        except (SMTPException, OSError):
            logger.exception("Password reset email could not be sent for user id %s.", user.pk)
