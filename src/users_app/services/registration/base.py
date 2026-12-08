from abc import ABC, abstractmethod

from django.db import IntegrityError, transaction

from src.users_app.exceptions import EmailAlreadyRegistered
from src.users_app.repositories.user_repository import UserRepository


class Registration(ABC):
    role = None

    def __init__(self, user_repository=UserRepository):
        self._user_repository = user_repository

    @abstractmethod
    def register(self, data):
        raise NotImplementedError

    def _create_account(self, data):
        email = data["email"]
        if self._user_repository.email_exists(email):
            raise EmailAlreadyRegistered()
        try:
            with transaction.atomic():
                return self._user_repository.create_user(role=self.role, **data)
        except IntegrityError as error:
            if self._user_repository.email_exists(email):
                raise EmailAlreadyRegistered() from error
            raise
