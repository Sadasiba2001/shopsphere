from abc import ABC, abstractmethod

from django.db import IntegrityError, transaction

from src.notifications_app.services.email_notifications import EmailNotifications
from src.users_app.exceptions import EmailAlreadyRegistered
from src.users_app.repositories.user_repository import UserRepository


class Registration(ABC):
    role = None

    def __init__(self, user_repository=UserRepository, notifications=None):
        self._user_repository = user_repository
        self._notifications = notifications or EmailNotifications()

    @abstractmethod
    def register(self, data):
        raise NotImplementedError

    def _create_account(self, data):
        email = data["email"]
        if self._user_repository.email_exists(email):
            raise EmailAlreadyRegistered()
        try:
            with transaction.atomic():
                user = self._user_repository.create_user(role=self.role, **data)
                transaction.on_commit(lambda: self._notifications.send_welcome(user), robust=True)
                return user
        except IntegrityError as error:
            if self._user_repository.email_exists(email):
                raise EmailAlreadyRegistered() from error
            raise
