from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.users_app.models import User
from src.users_app.validators import phone_number_validator


class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "phone", "role", "date_joined")
        read_only_fields = fields


class ProfileUpdateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    phone = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        validators=[phone_number_validator],
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide at least one of: first_name, last_name, phone.")
        return attrs
