from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.inventory_app.models import MAX_STOCK_QUANTITY
from src.products_app.serializers.product_image_serializer import ProductImageSerializer
from src.products_app.serializers.product_serializer import ProductSummarySerializer
from src.products_app.serializers.product_variant_serializer import VariantSummarySerializer

MONEY_FIELD_OPTIONS = {"max_digits": 20, "decimal_places": 2, "read_only": True}


class CartLineSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    product = ProductSummarySerializer(read_only=True)
    variant = VariantSummarySerializer(read_only=True)
    thumbnail = serializers.SerializerMethodField()
    quantity = serializers.IntegerField(read_only=True)
    original_unit_price = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    unit_price = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    discount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    item_total = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    status = serializers.CharField(read_only=True)
    is_available = serializers.BooleanField(read_only=True)
    problem = serializers.CharField(read_only=True, allow_null=True)

    def get_thumbnail(self, line):
        image = line.product.image_for(line.variant.color)
        return ProductImageSerializer(image, context=self.context).data["thumbnail"] if image else None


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
    variant_id = serializers.IntegerField(min_value=1, required=False)
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_STOCK_QUANTITY, required=False, default=1)


class CartItemUpdateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_STOCK_QUANTITY)
