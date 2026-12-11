from rest_framework import serializers

from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.users_app.models import AccountStatus, User, UserAdminAction
from src.users_app.repositories.user_repository import ORDERINGS
from src.users_app.serializers.user_serializer import UserProfileSerializer
from src.users_app.services.account_status_policy import is_protected

REASON_MAX_LENGTH = 1000


class AdminUserListQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=100)
    role = serializers.ChoiceField(choices=User.Role.choices, required=False)
    status = serializers.ChoiceField(choices=AccountStatus.choices, required=False)
    ordering = ordering_field(ORDERINGS)


class AccountReasonSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=REASON_MAX_LENGTH)


class ReactivateAccountSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=REASON_MAX_LENGTH, required=False, allow_blank=True, default="")


class AdminUserSerializer(UserProfileSerializer):
    shop = serializers.SerializerMethodField()
    is_protected = serializers.SerializerMethodField()

    class Meta(UserProfileSerializer.Meta):
        fields = (
            *UserProfileSerializer.Meta.fields,
            "account_status",
            "status_reason",
            "suspended_at",
            "deleted_at",
            "last_login",
            "is_protected",
            "shop",
        )
        read_only_fields = fields

    def get_shop(self, user):
        shop = getattr(user, "shop", None)
        if shop is None:
            return None
        return {"id": shop.id, "name": shop.name, "approval_status": shop.approval_status}

    def get_is_protected(self, user):
        return is_protected(user)


class UserAdminActionSerializer(serializers.ModelSerializer):
    performed_by = serializers.SerializerMethodField()

    class Meta:
        model = UserAdminAction
        fields = ("id", "action", "reason", "performed_by", "created_at")
        read_only_fields = fields

    def get_performed_by(self, entry):
        admin = entry.performed_by
        return {"id": admin.id, "email": admin.email} if admin else None
