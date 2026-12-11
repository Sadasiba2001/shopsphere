from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.customers_app.models import Address, AddressType
from src.customers_app.validators import INDIA, INVALID_COUNTRY_MESSAGE, is_valid_country, postal_code_error
from src.users_app.validators import phone_number_validator


class AddressSerializer(serializers.ModelSerializer):

    class Meta:
        model = Address
        fields = (
            "id",
            "full_name",
            "phone",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "postal_code",
            "country",
            "address_type",
            "is_default",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class AddressInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=15, validators=[phone_number_validator])
    address_line1 = serializers.CharField(max_length=255)
    address_line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    postal_code = serializers.CharField(max_length=10)
    country = serializers.CharField(max_length=2, required=False, default=INDIA)
    address_type = serializers.ChoiceField(choices=AddressType.choices, required=False, default=AddressType.HOME)

    def validate_country(self, value):
        country = value.upper()
        if not is_valid_country(country):
            raise serializers.ValidationError(INVALID_COUNTRY_MESSAGE)
        return country

    def validate_postal_code(self, value):
        return value.upper()

    def validate(self, attrs):
        if self.partial and not attrs:
            raise serializers.ValidationError("Provide at least one address field to update.")
        if "postal_code" in attrs or "country" in attrs:
            current = self.context.get("address")
            country = attrs.get("country", getattr(current, "country", INDIA))
            postal_code = attrs.get("postal_code", getattr(current, "postal_code", ""))
            error = postal_code_error(country, postal_code)
            if error:
                raise serializers.ValidationError({"postal_code": [error]})
        return attrs


class AddressCreateSerializer(AddressInputSerializer):
    is_default = serializers.BooleanField(required=False, default=False)
