from src.users_app.exceptions import SellerPhoneRequired
from src.users_app.models import User
from src.users_app.services.registration.base import Registration


class SellerRegistration(Registration):
    role = User.Role.SELLER

    def register(self, data):
        if not data.get("phone"):
            raise SellerPhoneRequired()
        return self._create_account(data)
