from django.contrib.auth import authenticate
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from src.users_app.exceptions import InvalidCredentials, InvalidRefreshToken
from src.users_app.repositories.user_repository import UserRepository


class AuthService:

    def __init__(self, user_repository=UserRepository):
        self._user_repository = user_repository

    def login(self, email, password):
        user = authenticate(email=email, password=password)
        if user is None:
            raise InvalidCredentials()
        self._user_repository.update_last_login(user)
        return user, self._issue_tokens(user)

    def refresh_access_token(self, refresh_token):
        try:
            refresh = RefreshToken(refresh_token)
        except TokenError as error:
            raise InvalidRefreshToken() from error

        user = self._user_repository.get_by_id(refresh.get(api_settings.USER_ID_CLAIM))
        if user is None or not user.is_active or self._is_revoked(refresh, user):
            raise InvalidRefreshToken()
        return str(refresh.access_token)

    @staticmethod
    def _issue_tokens(user):
        refresh = RefreshToken.for_user(user)
        return {"access": str(refresh.access_token), "refresh": str(refresh)}

    @staticmethod
    def _is_revoked(token, user):
        if not api_settings.CHECK_REVOKE_TOKEN:
            return False
        return token.get(api_settings.REVOKE_TOKEN_CLAIM) != get_md5_hash_password(user.password)
