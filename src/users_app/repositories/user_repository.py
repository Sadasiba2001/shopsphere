from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class UserRepository:

    @staticmethod
    def create_user(role, email, password, first_name, last_name="", phone=""):
        return User.objects.create_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role,
        )

    @staticmethod
    def email_exists(email):
        return User.objects.filter(email__iexact=email).exists()

    @staticmethod
    def get_by_id(user_id):
        return User.objects.filter(pk=user_id).first()

    @staticmethod
    def get_active_by_id(user_id):
        return User.objects.filter(pk=user_id, is_active=True).first()

    @staticmethod
    def get_active_by_email(email):
        return User.objects.filter(email__iexact=email, is_active=True).first()

    @staticmethod
    def update_fields(user, changes):
        for field_name, value in changes.items():
            setattr(user, field_name, value)
        user.save(update_fields=list(changes))
        return user

    @staticmethod
    def set_password(user, raw_password):
        user.set_password(raw_password)
        user.save(update_fields=["password"])

    @staticmethod
    def update_last_login(user):
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
