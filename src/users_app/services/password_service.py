from src.users_app.exceptions import IncorrectCurrentPassword
from src.users_app.repositories.user_repository import UserRepository


class PasswordService:

    def __init__(self, user_repository=UserRepository):
        self._user_repository = user_repository

    def change_password(self, user, current_password, new_password):
        if not user.check_password(current_password):
            raise IncorrectCurrentPassword()
        self._user_repository.set_password(user, new_password)
