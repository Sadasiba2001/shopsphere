from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.serializers.product_serializer import ProductSummarySerializer
from src.wishlist_app.models import WishlistItem


class WishlistItemInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)


class WishlistItemSerializer(serializers.ModelSerializer):
    product = ProductSummarySerializer(read_only=True)
    is_available = serializers.BooleanField(read_only=True)

    class Meta:
        model = WishlistItem
        fields = ("id", "product", "is_available", "created_at")
        read_only_fields = fields
