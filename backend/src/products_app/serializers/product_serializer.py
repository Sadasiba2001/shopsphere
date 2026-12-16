from decimal import Decimal

from rest_framework import serializers

from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.common.storage.media_files import resolve_image_url
from src.inventory_app.models import MAX_STOCK_QUANTITY
from src.products_app.models import Product
from src.products_app.option_choices import size_rank
from src.products_app.repositories.product_repository import ORDERINGS
from src.products_app.serializers.category_serializer import CategorySerializer
from src.products_app.serializers.product_image_serializer import ProductImageSerializer
from src.products_app.serializers.product_variant_serializer import (
    ManagedProductVariantSerializer,
    ProductVariantSerializer,
    VariantOptionSerializer,
)
from src.products_app.services.product_stock import options_of, product_quantity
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


class ProductCreateSerializer(ProductInputSerializer):
    initial_quantity = serializers.IntegerField(
        required=False,
        default=0,
        min_value=0,
        max_value=MAX_STOCK_QUANTITY,
    )
    options = VariantOptionSerializer(many=True, required=False, default=list)

    def validate(self, attrs):
        if attrs["options"] and attrs["initial_quantity"]:
            raise serializers.ValidationError({"initial_quantity": ["Enter the stock for each size or colour instead."]})
        return super().validate(attrs)


class ProductListQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, max_length=100)
    category = serializers.IntegerField(required=False, min_value=1)
    brand = serializers.CharField(required=False, max_length=100)
    min_price = serializers.DecimalField(required=False, min_value=Decimal(0), **PRICE_FIELD_OPTIONS)
    max_price = serializers.DecimalField(required=False, min_value=Decimal(0), **PRICE_FIELD_OPTIONS)
    ordering = ordering_field(ORDERINGS)
    in_stock = serializers.BooleanField(required=False, allow_null=True, default=None)

    def validate(self, attrs):
        min_price, max_price = attrs.get("min_price"), attrs.get("max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise serializers.ValidationError({"min_price": ["Must not be greater than max_price."]})
        return attrs


class ProductSearchQuerySerializer(ProductListQuerySerializer):
    search = serializers.CharField(max_length=100)


class SellerProductListQuerySerializer(ProductListQuerySerializer):
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)
    archived = serializers.BooleanField(required=False, default=False)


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
    main_thumbnail = serializers.SerializerMethodField()
    images = ProductImageSerializer(many=True, read_only=True)
    in_stock = serializers.SerializerMethodField()
    has_options = serializers.SerializerMethodField()
    variants = serializers.SerializerMethodField()
    average_rating = serializers.DecimalField(max_digits=2, decimal_places=1, read_only=True)
    review_count = serializers.IntegerField(read_only=True)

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
            "in_stock",
            "has_options",
            "variants",
            "average_rating",
            "review_count",
            "brand",
            "main_image",
            "main_thumbnail",
            "images",
            "category",
            "shop",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_main_image(self, product):
        return self._primary_image_field(product, "image")

    def get_main_thumbnail(self, product):
        return self._primary_image_field(product, "thumbnail")

    def _primary_image_field(self, product, field_name):
        primary_image = next((image for image in product.images.all() if image.is_primary), None)
        if primary_image is None:
            return None
        return ProductImageSerializer(primary_image, context=self.context).data[field_name]

    def get_in_stock(self, product):
        return product_quantity(product) > 0

    def get_has_options(self, product):
        return any(variant.is_active for variant in options_of(product))

    def get_variants(self, product):
        active_options = [variant for variant in options_of(product) if variant.is_active]
        active_options.sort(key=lambda variant: size_rank(variant.size))
        return ProductVariantSerializer(active_options, many=True).data


class ProductSummarySerializer(ProductSerializer):

    class Meta(ProductSerializer.Meta):
        fields = (
            "id",
            "name",
            "slug",
            "brand",
            "price",
            "discount_price",
            "in_stock",
            "has_options",
            "main_image",
            "main_thumbnail",
            "shop",
        )
        read_only_fields = fields


class ProductCardSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    shop = ShopSummarySerializer(read_only=True)
    effective_price = serializers.DecimalField(read_only=True, **PRICE_FIELD_OPTIONS)
    in_stock = serializers.BooleanField(source="has_stock", read_only=True)
    average_rating = serializers.DecimalField(max_digits=2, decimal_places=1, read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    main_thumbnail = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "price",
            "discount_price",
            "effective_price",
            "in_stock",
            "average_rating",
            "review_count",
            "main_thumbnail",
            "category",
            "shop",
        )
        read_only_fields = fields

    def get_main_thumbnail(self, product):
        return resolve_image_url(product.primary_thumbnail or product.primary_image, self.context.get("request"))


class ManagedProductSerializer(ProductSerializer):
    available_quantity = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = (*ProductSerializer.Meta.fields, "is_active", "archived_at", "available_quantity")
        read_only_fields = fields

    def get_available_quantity(self, product):
        return product_quantity(product)

    def get_variants(self, product):
        return ManagedProductVariantSerializer(options_of(product), many=True).data
