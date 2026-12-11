from decimal import Decimal

from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.delivery_app.models import DeliveryPricing

MONEY_FIELD_OPTIONS = {"max_digits": 12, "decimal_places": 2}


class DeliveryPricingInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    charge = serializers.DecimalField(min_value=Decimal("0"), **MONEY_FIELD_OPTIONS)
    free_delivery_minimum = serializers.DecimalField(
        min_value=Decimal("0.01"),
        required=False,
        allow_null=True,
        default=None,
        **MONEY_FIELD_OPTIONS,
    )


class DeliveryPricingSerializer(serializers.ModelSerializer):
    created_by = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryPricing
        fields = ("id", "charge", "free_delivery_minimum", "created_by", "created_at")
        read_only_fields = fields

    def get_created_by(self, pricing):
        admin = pricing.created_by
        return None if admin is None else {"id": admin.id, "email": admin.email}
