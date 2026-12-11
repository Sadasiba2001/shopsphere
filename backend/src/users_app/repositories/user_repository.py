from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from src.common.ordering import apply_ordering
from src.users_app.models import AccountStatus

User = get_user_model()

ACCOUNT_STATUS_FILTERS = {
    AccountStatus.ACTIVE: Q(is_active=True),
    AccountStatus.SUSPENDED: Q(is_active=False, suspended_at__isnull=False),
    AccountStatus.DEACTIVATED: Q(is_active=False, suspended_at__isnull=True, deleted_at__isnull=True),
    AccountStatus.DELETED: Q(deleted_at__isnull=False),
}

ORDERINGS = {
    "newest": ("-date_joined", "-id"),
    "oldest": ("date_joined", "id"),
    "name": ("first_name", "last_name", "id"),
    "-name": ("-first_name", "-last_name", "-id"),
}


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
    def list_active_admins():
        return list(User.objects.filter(role=User.Role.ADMIN, is_active=True))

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

    @staticmethod
    def lock(user_id):
        return User.objects.select_for_update().filter(pk=user_id).first()

    @staticmethod
    def lock_active(user_ids):
        users = User.objects.select_for_update(no_key=True).filter(pk__in=user_ids, is_active=True)
        return set(users.order_by("pk").values_list("pk", flat=True))

    @staticmethod
    def get_with_shop(user_id):
        return User.objects.select_related("shop").filter(pk=user_id).first()

    @staticmethod
    def list_all(filters):
        users = User.objects.select_related("shop")
        for term in (filters.get("search") or "").split():
            users = users.filter(
                Q(email__icontains=term)
                | Q(first_name__icontains=term)
                | Q(last_name__icontains=term)
                | Q(phone__icontains=term)
            )
        if filters.get("role"):
            users = users.filter(role=filters["role"])
        if filters.get("status"):
            users = users.filter(ACCOUNT_STATUS_FILTERS[filters["status"]])
        else:
            users = users.filter(deleted_at__isnull=True)
        return apply_ordering(users, ORDERINGS, filters.get("ordering"))
