from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.inventory_app.models import MAX_STOCK_QUANTITY
from src.products_app.serializers.product_serializer import ProductSerializer

MONEY_FIELD_OPTIONS = {"max_digits": 20, "decimal_places": 2, "read_only": True}


class CartProductSerializer(ProductSerializer):

    class Meta(ProductSerializer.Meta):
        fields = (
            "id",
            "name",
            "slug",
            "brand",
            "price",
            "discount_price",
            "in_stock",
            "main_image",
            "main_thumbnail",
            "shop",
        )
        read_only_fields = fields


class CartLineSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    product = CartProductSerializer(read_only=True)
    quantity = serializers.IntegerField(read_only=True)
    original_unit_price = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    unit_price = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    discount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    item_total = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    status = serializers.CharField(read_only=True)
    is_available = serializers.BooleanField(read_only=True)
    problem = serializers.CharField(read_only=True, allow_null=True)


class CartSerializer(serializers.Serializer):
    items = CartLineSerializer(source="lines", many=True, read_only=True)
    item_count = serializers.IntegerField(read_only=True)
    subtotal = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    discount_total = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    delivery_charge = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    total = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    has_issues = serializers.BooleanField(read_only=True)


class CartItemAddSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_STOCK_QUANTITY, required=False, default=1)


class CartItemUpdateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_STOCK_QUANTITY)
