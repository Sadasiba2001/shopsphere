from dataclasses import dataclass

from django.db import IntegrityError

from src.users_app.exceptions import (
    AccountInactive,
    EmailAlreadyRegistered,
    GoogleAccountAlreadyLinked,
    GoogleAccountInUse,
    GoogleAccountNotLinked,
    GoogleEmailMismatch,
    GoogleEmailNotVerified,
    GoogleSignInNotAllowed,
    IncorrectPassword,
)
from src.users_app.repositories.google_account_repository import GoogleAccountRepository
from src.users_app.repositories.user_repository import UserRepository
from src.users_app.services.account_status_policy import is_protected
from src.users_app.services.auth_service import AuthService
from src.users_app.services.google_token_verifier import GoogleTokenVerifier
from src.users_app.services.registration.google_customer_registration import GoogleCustomerRegistration


@dataclass(frozen=True)
class GoogleSignIn:
    user: object
    tokens: dict
    created: bool


class GoogleAuthService:

    def __init__(
        self,
        verifier=None,
        registration=None,
        auth_service=None,
        user_repository=UserRepository,
        google_repository=GoogleAccountRepository,
    ):
        self._verifier = verifier or GoogleTokenVerifier()
        self._registration = registration or GoogleCustomerRegistration()
        self._auth_service = auth_service or AuthService()
        self._user_repository = user_repository
        self._google_repository = google_repository

    def sign_in(self, token):
        identity = self._verified_identity(token)
        user = self._google_repository.get_user_by_subject(identity.subject)
        created = False
        if user is None:
            user, created = self._register(identity)
        self._ensure_can_use_google(user)
        self._user_repository.update_last_login(user)
        return GoogleSignIn(user=user, tokens=self._auth_service.issue_tokens(user), created=created)

    def link(self, user, token, password):
        if not user.check_password(password):
            raise IncorrectPassword()
        self._ensure_can_use_google(user)
        if self._google_repository.is_linked(user.id):
            raise GoogleAccountAlreadyLinked()
        identity = self._verified_identity(token)
        if identity.email != user.email.lower():
            raise GoogleEmailMismatch()
        if self._google_repository.subject_exists(identity.subject):
            raise GoogleAccountInUse()
        try:
            self._google_repository.create(user, identity.subject, identity.email)
        except IntegrityError as error:
            raise GoogleAccountInUse() from error
        return user

    def is_linked(self, user):
        return self._google_repository.is_linked(user.id)

    def _verified_identity(self, token):
        identity = self._verifier.verify(token)
        if not identity.email_verified:
            raise GoogleEmailNotVerified()
        return identity

    def _register(self, identity):
        if self._user_repository.email_exists(identity.email):
            raise GoogleAccountNotLinked()
        try:
            return self._registration.register(identity), True
        except (EmailAlreadyRegistered, IntegrityError) as error:
            user = self._google_repository.get_user_by_subject(identity.subject)
            if user is None:
                raise GoogleAccountNotLinked() from error
            return user, False

    @staticmethod
    def _ensure_can_use_google(user):
        if is_protected(user):
            raise GoogleSignInNotAllowed()
        if not user.is_active:
            raise AccountInactive()
