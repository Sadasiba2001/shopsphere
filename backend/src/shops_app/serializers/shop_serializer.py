from rest_framework import serializers

from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.shops_app.models import Shop, ShopApprovalStatus
from src.shops_app.repositories.shop_repository import ORDERINGS
from src.shops_app.services import shop_status_policy
from src.shops_app.validators import (
    country_code_validator,
    gst_number_validator,
    postal_code_validator,
)
from src.users_app.models import User
from src.users_app.validators import phone_number_validator


class ShopDetailsSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    name = serializers.CharField(max_length=150)
    description = serializers.CharField(required=False, allow_blank=True, max_length=5000)
    business_email = serializers.EmailField(required=False, allow_blank=True)
    business_phone = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        validators=[phone_number_validator],
    )
    gst_number = serializers.CharField(max_length=15, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    postal_code = serializers.CharField(
        max_length=10,
        required=False,
        allow_blank=True,
        validators=[postal_code_validator],
    )
    country = serializers.CharField(max_length=2, required=False)

    def validate_business_email(self, value):
        return value.lower()

    def validate_gst_number(self, value):
        normalized_value = value.upper()
        if normalized_value:
            gst_number_validator(normalized_value)
        return normalized_value

    def validate_country(self, value):
        normalized_value = value.upper()
        country_code_validator(normalized_value)
        return normalized_value

    def validate(self, attrs):
        if self.partial and not attrs:
            raise serializers.ValidationError("Provide at least one shop field to update.")
        return attrs


class AdminActionReasonSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=1000)


class ShopListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ShopApprovalStatus.choices, required=False)
    search = serializers.CharField(max_length=150, required=False, allow_blank=True)
    ordering = ordering_field(ORDERINGS)


class UserSummarySerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name")
        read_only_fields = fields


class ShopSerializer(serializers.ModelSerializer):
    can_sell = serializers.SerializerMethodField()

    class Meta:
        model = Shop
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "business_email",
            "business_phone",
            "gst_number",
            "address",
            "city",
            "state",
            "postal_code",
            "country",
            "approval_status",
            "rejection_reason",
            "suspension_reason",
            "suspended_at",
            "can_sell",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_can_sell(self, shop):
        return shop_status_policy.can_sell(shop)


class AdminShopSerializer(ShopSerializer):
    owner = UserSummarySerializer(read_only=True)
    reviewed_by = UserSummarySerializer(read_only=True)

    class Meta(ShopSerializer.Meta):
        fields = (*ShopSerializer.Meta.fields, "owner", "reviewed_by")
        read_only_fields = fields
