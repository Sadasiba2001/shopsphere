from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.users_app.models import User
from src.users_app.password_policy import collect_password_errors
from src.users_app.validators import phone_number_validator


class RegistrationSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    phone = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        validators=[phone_number_validator],
    )

    def validate_email(self, value):
        return value.lower()

    def validate(self, attrs):
        candidate_user = User(
            email=attrs["email"],
            first_name=attrs["first_name"],
            last_name=attrs.get("last_name", ""),
        )
        password_errors = collect_password_errors(attrs["password"], candidate_user)
        if password_errors:
            raise serializers.ValidationError({"password": password_errors})
        return attrs
