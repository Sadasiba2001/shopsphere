from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)


class UserManager(BaseUserManager):

    @classmethod
    def normalize_email(cls, email):
        return super().normalize_email(email).lower()

    def get_by_natural_key(self, username):
        return self.get(**{f"{self.model.USERNAME_FIELD}__iexact": username})

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "ADMIN")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True")

        return self.create_user(email, password, **extra_fields)


class AccountStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    SUSPENDED = "SUSPENDED", "Suspended"
    DEACTIVATED = "DEACTIVATED", "Deactivated"
    DELETED = "DELETED", "Deleted"


class User(AbstractBaseUser, PermissionsMixin):

    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        SELLER = "SELLER", "Seller"
        ADMIN = "ADMIN", "Admin"

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    suspended_at = models.DateTimeField(null=True, blank=True)
    status_reason = models.TextField(blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name"]

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="users_user_email_ci_unique"),
            models.CheckConstraint(
                condition=Q(suspended_at__isnull=True) | Q(is_active=False),
                name="users_user_suspended_is_inactive",
            ),
            models.CheckConstraint(
                condition=Q(deleted_at__isnull=True) | Q(is_active=False),
                name="users_user_deleted_is_inactive",
            ),
        ]

    def __str__(self):
        return self.email

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    @property
    def account_status(self):
        if self.is_deleted:
            return AccountStatus.DELETED
        if self.is_active:
            return AccountStatus.ACTIVE
        return AccountStatus.SUSPENDED if self.suspended_at else AccountStatus.DEACTIVATED


class AccountAction(models.TextChoices):
    SUSPEND = "SUSPEND", "Suspend"
    DEACTIVATE = "DEACTIVATE", "Deactivate"
    REACTIVATE = "REACTIVATE", "Reactivate"


class UserAdminAction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="admin_actions")
    action = models.CharField(max_length=10, choices=AccountAction.choices)
    reason = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="performed_user_actions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(action__in=AccountAction.values), name="user_admin_action_valid"),
            models.CheckConstraint(
                condition=Q(action=AccountAction.REACTIVATE) | ~Q(reason=""),
                name="user_admin_action_requires_reason",
            ),
        ]

    def __str__(self):
        return f"{self.action} user {self.user_id}"


class DeletionInitiator(models.TextChoices):
    SELF = "SELF", "Account owner"
    ADMIN = "ADMIN", "Administrator"


class AccountDeletion(models.Model):

    Initiator = DeletionInitiator

    user = models.OneToOneField(User, on_delete=models.PROTECT, related_name="deletion")
    initiated_by = models.CharField(max_length=5, choices=DeletionInitiator.choices)
    performed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="performed_account_deletions")
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(initiated_by__in=DeletionInitiator.values),
                name="account_deletion_initiator_valid",
            ),
            models.CheckConstraint(
                condition=Q(initiated_by=DeletionInitiator.SELF) | ~Q(reason=""),
                name="account_deletion_by_admin_requires_reason",
            ),
        ]

    def __str__(self):
        return f"Deletion of user {self.user_id}"


class GoogleAccount(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="google_account")
    subject = models.CharField(max_length=255, unique=True)
    email = models.EmailField()
    linked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Google account of user {self.user_id}"
