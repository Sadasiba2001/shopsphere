from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.users_app.models import AccountDeletion, DeletionInitiator, User
from src.users_app.serializers.user_admin_serializer import REASON_MAX_LENGTH

DELETION_CONFIRMATION = "DELETE"


class DeleteOwnAccountSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    confirmation = serializers.CharField(max_length=20)
    reason = serializers.CharField(max_length=REASON_MAX_LENGTH, required=False, allow_blank=True, default="")

    def validate_confirmation(self, value):
        if value != DELETION_CONFIRMATION:
            raise serializers.ValidationError(f'Type "{DELETION_CONFIRMATION}" to confirm.')
        return value


class AccountDeletionListQuerySerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.Role.choices, required=False)
    initiated_by = serializers.ChoiceField(choices=DeletionInitiator.choices, required=False)


class DeletionBlockerSerializer(serializers.Serializer):
    code = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)
    count = serializers.IntegerField(read_only=True)


class OwnDeletionEligibilitySerializer(serializers.Serializer):
    can_delete = serializers.BooleanField(read_only=True)
    blockers = DeletionBlockerSerializer(many=True, read_only=True)


class AccountDeletionSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    performed_by = serializers.SerializerMethodField()

    class Meta:
        model = AccountDeletion
        fields = ("id", "user", "initiated_by", "performed_by", "reason", "created_at")
        read_only_fields = fields

    def get_user(self, deletion):
        return {"id": deletion.user_id, "role": deletion.user.role}

    def get_performed_by(self, deletion):
        return {"id": deletion.performed_by_id, "email": deletion.performed_by.email}


class AdminDeletionEligibilitySerializer(OwnDeletionEligibilitySerializer):
    user = serializers.SerializerMethodField()
    deletion = AccountDeletionSerializer(read_only=True)

    def get_user(self, eligibility):
        user = eligibility.user
        return {"id": user.id, "role": user.role, "account_status": user.account_status}
