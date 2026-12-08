from decimal import Decimal

from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.models import Product
from src.products_app.repositories.product_repository import ORDERINGS
from src.products_app.serializers.category_serializer import CategorySerializer
from src.products_app.serializers.product_image_serializer import ProductImageSerializer
from src.products_app.validators import sku_validator
from src.shops_app.models import Shop

PRICE_FIELD_OPTIONS = {"max_digits": 12, "decimal_places": 2}
MIN_PRICE = Decimal("0.01")


class ProductInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    category = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=200)
    short_description = serializers.CharField(required=False, allow_blank=True, max_length=300)
    description = serializers.CharField(required=False, allow_blank=True, max_length=10000)
    sku = serializers.CharField(max_length=64)
    price = serializers.DecimalField(min_value=MIN_PRICE, **PRICE_FIELD_OPTIONS)
    discount_price = serializers.DecimalField(
        required=False,
        allow_null=True,
        min_value=MIN_PRICE,
        **PRICE_FIELD_OPTIONS,
    )
    brand = serializers.CharField(required=False, allow_blank=True, max_length=100)

    def validate_sku(self, value):
        normalized_value = value.upper()
        sku_validator(normalized_value)
        return normalized_value

    def validate(self, attrs):
        if self.partial and not attrs:
            raise serializers.ValidationError("Provide at least one product field to update.")
        return attrs


class ProductListQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, max_length=100)
    category = serializers.IntegerField(required=False, min_value=1)
    brand = serializers.CharField(required=False, max_length=100)
    min_price = serializers.DecimalField(required=False, min_value=Decimal(0), **PRICE_FIELD_OPTIONS)
    max_price = serializers.DecimalField(required=False, min_value=Decimal(0), **PRICE_FIELD_OPTIONS)
    ordering = serializers.ChoiceField(choices=sorted(ORDERINGS), required=False)

    def validate(self, attrs):
        min_price, max_price = attrs.get("min_price"), attrs.get("max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise serializers.ValidationError({"min_price": ["Must not be greater than max_price."]})
        return attrs


class ProductSearchQuerySerializer(ProductListQuerySerializer):
    search = serializers.CharField(max_length=100)


class SellerProductListQuerySerializer(ProductListQuerySerializer):
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)


class AdminProductListQuerySerializer(SellerProductListQuerySerializer):
    shop = serializers.IntegerField(required=False, min_value=1)


class ShopSummarySerializer(serializers.ModelSerializer):

    class Meta:
        model = Shop
        fields = ("id", "name", "slug")
        read_only_fields = fields


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    shop = ShopSummarySerializer(read_only=True)
    effective_price = serializers.DecimalField(read_only=True, **PRICE_FIELD_OPTIONS)
    main_image = serializers.SerializerMethodField()
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "short_description",
            "description",
            "sku",
            "price",
            "discount_price",
            "effective_price",
            "brand",
            "main_image",
            "images",
            "category",
            "shop",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_main_image(self, product):
        primary_image = next((image for image in product.images.all() if image.is_primary), None)
        if primary_image is None:
            return None
        return ProductImageSerializer(primary_image, context=self.context).data["image"]


class ManagedProductSerializer(ProductSerializer):

    class Meta(ProductSerializer.Meta):
        fields = (*ProductSerializer.Meta.fields, "is_active")
        read_only_fields = fields
