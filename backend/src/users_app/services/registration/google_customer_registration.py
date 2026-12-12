from django.db import transaction

from src.users_app.models import User
from src.users_app.repositories.google_account_repository import GoogleAccountRepository
from src.users_app.services.registration.base import Registration


class GoogleCustomerRegistration(Registration):
    role = User.Role.CUSTOMER

    def __init__(self, google_repository=GoogleAccountRepository, **kwargs):
        super().__init__(**kwargs)
        self._google_repository = google_repository

    def register(self, identity):
        data = {
            "email": identity.email,
            "password": None,
            "first_name": identity.first_name,
            "last_name": identity.last_name,
        }
        with transaction.atomic():
            user = self._create_account(data)
            self._google_repository.create(user, identity.subject, identity.email)
        return user
