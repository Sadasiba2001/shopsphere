from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.common.storage.image_validation import validate_image_file
from src.common.storage.media_files import resolve_image_url
from src.products_app.models import ProductImage


class ProductImageUploadSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    image = serializers.FileField(validators=[validate_image_file])
    alt_text = serializers.CharField(required=False, allow_blank=True, max_length=200, default="")
    is_primary = serializers.BooleanField(required=False, default=False)


class ProductImageSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ("id", "image", "alt_text", "is_primary", "created_at")
        read_only_fields = fields

    def get_image(self, product_image):
        return resolve_image_url(product_image.image, self.context.get("request"))
