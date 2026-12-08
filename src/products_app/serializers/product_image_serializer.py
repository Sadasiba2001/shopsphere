from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.models import ProductImage
from src.products_app.validators import validate_image_file


class ProductImageUploadSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    image = serializers.FileField(validators=[validate_image_file])
    alt_text = serializers.CharField(required=False, allow_blank=True, max_length=200, default="")
    is_primary = serializers.BooleanField(required=False, default=False)


class ProductImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductImage
        fields = ("id", "image", "alt_text", "is_primary", "created_at")
        read_only_fields = fields
