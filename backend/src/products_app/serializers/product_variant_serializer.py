from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.inventory_app.models import MAX_STOCK_QUANTITY
from src.products_app.models import ProductVariant
from src.products_app.option_choices import COLOR_SWATCHES, COLORS, SIZES
from src.products_app.services.product_stock import variant_quantity


class VariantOptionSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    size = serializers.ChoiceField(choices=SIZES, required=False, allow_blank=True, default="")
    color = serializers.ChoiceField(choices=COLORS, required=False, allow_blank=True, default="")
    initial_quantity = serializers.IntegerField(min_value=0, max_value=MAX_STOCK_QUANTITY, required=False, default=0)

    def validate(self, attrs):
        if not attrs["size"] and not attrs["color"]:
            raise serializers.ValidationError("Choose a size, a colour or both.")
        return attrs


class VariantAddSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    options = VariantOptionSerializer(many=True, allow_empty=False)


class VariantSummarySerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductVariant
        fields = ("id", "size", "color", "label", "is_active")
        read_only_fields = fields


class ProductVariantSerializer(serializers.ModelSerializer):
    swatch = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = ("id", "size", "color", "label", "swatch", "in_stock")
        read_only_fields = fields

    def get_swatch(self, variant):
        return COLOR_SWATCHES.get(variant.color)

    def get_in_stock(self, variant):
        return variant_quantity(variant) > 0


class ManagedProductVariantSerializer(ProductVariantSerializer):
    available_quantity = serializers.SerializerMethodField()

    class Meta(ProductVariantSerializer.Meta):
        fields = (*ProductVariantSerializer.Meta.fields, "is_active", "available_quantity")
        read_only_fields = fields

    def get_available_quantity(self, variant):
        return variant_quantity(variant)
