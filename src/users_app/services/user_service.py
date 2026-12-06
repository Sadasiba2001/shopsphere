from src.users_app.repositories.user_repository import UserRepository


class UserService:

    @staticmethod
    def register_user(user_data):

        existing_user = UserRepository.get_by_email(
            user_data["email"]
        )

        if existing_user:
            raise ValueError("Email is already registered")

        return UserRepository.create_user(user_data)