from src.users_app.models import User
from src.users_app.services.registration.base import Registration


class CustomerRegistration(Registration):
    role = User.Role.CUSTOMER

    def register(self, data):
        return self._create_account(data)
