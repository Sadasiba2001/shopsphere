from rest_framework import serializers

from src.common.ordering import DATE_ORDERINGS, ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.inventory_app.models import MAX_STOCK_QUANTITY, Inventory, MovementType, StockMovement
from src.inventory_app.repositories.inventory_repository import ORDERINGS
from src.products_app.models import Product
from src.products_app.serializers.product_serializer import ShopSummarySerializer
from src.products_app.serializers.product_variant_serializer import VariantSummarySerializer
from src.shops_app.serializers.shop_serializer import UserSummarySerializer


class StockInSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_STOCK_QUANTITY)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    reference = serializers.CharField(required=False, allow_blank=True, max_length=64, default="")


class StockOutSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_STOCK_QUANTITY)
    reason = serializers.CharField(max_length=255)
    reference = serializers.CharField(required=False, allow_blank=True, max_length=64, default="")


class StockAdjustmentSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    new_quantity = serializers.IntegerField(min_value=0, max_value=MAX_STOCK_QUANTITY)
    reason = serializers.CharField(max_length=255)


class LowStockThresholdSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    low_stock_threshold = serializers.IntegerField(min_value=0, max_value=MAX_STOCK_QUANTITY)


class InventoryListQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, max_length=100)
    category = serializers.IntegerField(required=False, min_value=1)
    ordering = ordering_field(ORDERINGS)


class AdminInventoryListQuerySerializer(InventoryListQuerySerializer):
    shop = serializers.IntegerField(required=False, min_value=1)


class MovementListQuerySerializer(serializers.Serializer):
    movement_type = serializers.ChoiceField(choices=MovementType.choices, required=False)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    ordering = ordering_field(DATE_ORDERINGS)

    def validate(self, attrs):
        date_from, date_to = attrs.get("date_from"), attrs.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({"date_from": ["Must not be after date_to."]})
        return attrs


class AdminMovementListQuerySerializer(MovementListQuerySerializer):
    shop = serializers.IntegerField(required=False, min_value=1)
    product = serializers.IntegerField(required=False, min_value=1)
    reference = serializers.CharField(required=False, max_length=64)


class InventoryProductSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = ("id", "name", "slug", "sku", "is_active")
        read_only_fields = fields


class InventorySerializer(serializers.ModelSerializer):
    product = InventoryProductSerializer(read_only=True)
    variant = VariantSummarySerializer(read_only=True)
    in_stock = serializers.SerializerMethodField()
    is_low_stock = serializers.SerializerMethodField()

    class Meta:
        model = Inventory
        fields = (
            "product",
            "variant",
            "available_quantity",
            "low_stock_threshold",
            "in_stock",
            "is_low_stock",
            "updated_at",
        )
        read_only_fields = fields

    def get_in_stock(self, inventory):
        return inventory.available_quantity > 0

    def get_is_low_stock(self, inventory):
        return inventory.available_quantity <= inventory.low_stock_threshold


class AdminInventorySerializer(InventorySerializer):
    shop = ShopSummarySerializer(source="product.shop", read_only=True)

    class Meta(InventorySerializer.Meta):
        fields = (*InventorySerializer.Meta.fields, "shop")
        read_only_fields = fields


class StockMovementSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source="inventory.product_id", read_only=True)
    variant = VariantSummarySerializer(source="inventory.variant", read_only=True)
    change = serializers.SerializerMethodField()
    performed_by_role = serializers.CharField(source="performed_by.role", read_only=True, default=None)

    class Meta:
        model = StockMovement
        fields = (
            "id",
            "product_id",
            "variant",
            "movement_type",
            "quantity",
            "change",
            "previous_quantity",
            "new_quantity",
            "reason",
            "reference",
            "performed_by_role",
            "created_at",
        )
        read_only_fields = fields

    def get_change(self, movement):
        return movement.new_quantity - movement.previous_quantity


class AdminStockMovementSerializer(StockMovementSerializer):
    performed_by = UserSummarySerializer(read_only=True)
    shop = ShopSummarySerializer(source="inventory.product.shop", read_only=True)

    class Meta(StockMovementSerializer.Meta):
        fields = (*StockMovementSerializer.Meta.fields, "performed_by", "shop")
        read_only_fields = fields
