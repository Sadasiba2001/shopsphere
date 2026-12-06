from django.contrib.auth import get_user_model

User = get_user_model()


class UserRepository:

    @staticmethod
    def create_user(user_data):
        return User.objects.create_user(
            email=user_data["email"],
            password=user_data["password"],
            first_name=user_data["first_name"],
            last_name=user_data.get("last_name", ""),
            phone=user_data.get("phone", ""),
            role=user_data["role"],
        )

    @staticmethod
    def get_by_email(email):
        return User.objects.filter(email=email).first()