from src.users_app.exceptions import SellerPhoneRequired
from src.users_app.models import User
from src.users_app.repositories.user_repository import UserRepository

EDITABLE_PROFILE_FIELDS = ("first_name", "last_name", "phone")


class ProfileService:

    def __init__(self, user_repository=UserRepository):
        self._user_repository = user_repository

    def update_profile(self, user, data):
        changes = {field_name: data[field_name] for field_name in EDITABLE_PROFILE_FIELDS if field_name in data}
        if user.role == User.Role.SELLER and changes.get("phone") == "":
            raise SellerPhoneRequired()
        return self._user_repository.update_fields(user, changes)
