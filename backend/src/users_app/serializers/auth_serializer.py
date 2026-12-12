from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin

GOOGLE_TOKEN_MAX_LENGTH = 4096


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        return value.lower()


class TokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class GoogleTokenSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    id_token = serializers.CharField(write_only=True, max_length=GOOGLE_TOKEN_MAX_LENGTH)


class GoogleLinkSerializer(GoogleTokenSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
