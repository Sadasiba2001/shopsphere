from rest_framework import serializers

from src.cart_app.serializers.cart_serializer import MONEY_FIELD_OPTIONS, CartLineSerializer
from src.common.serializers import RejectUnknownFieldsMixin
from src.customers_app.serializers.address_serializer import AddressSerializer


class CheckoutPreviewInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    address_id = serializers.IntegerField(min_value=1)


class CheckoutPreviewSerializer(serializers.Serializer):
    address = AddressSerializer(read_only=True)
    items = CartLineSerializer(source="summary.lines", many=True, read_only=True)
    item_count = serializers.IntegerField(source="summary.item_count", read_only=True)
    subtotal = serializers.DecimalField(source="summary.subtotal", **MONEY_FIELD_OPTIONS)
    discount_total = serializers.DecimalField(source="summary.discount_total", **MONEY_FIELD_OPTIONS)
    delivery_charge = serializers.DecimalField(source="summary.delivery_charge", **MONEY_FIELD_OPTIONS)
    total = serializers.DecimalField(source="summary.total", **MONEY_FIELD_OPTIONS)
