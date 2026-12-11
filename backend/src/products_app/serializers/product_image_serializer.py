from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.common.storage.image_validation import validate_image_file
from src.common.storage.media_files import resolve_image_url
from src.products_app.models import ProductImage
from src.products_app.option_choices import COLORS


class ProductImageUploadSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    image = serializers.FileField(validators=[validate_image_file])
    alt_text = serializers.CharField(required=False, allow_blank=True, max_length=200, default="")
    is_primary = serializers.BooleanField(required=False, default=False)
    color = serializers.ChoiceField(choices=COLORS, required=False, allow_blank=True, default="")


class ProductImageReplaceSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    image = serializers.FileField(validators=[validate_image_file])


class ProductImageUpdateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    alt_text = serializers.CharField(required=False, allow_blank=True, max_length=200)
    is_primary = serializers.BooleanField(required=False)
    color = serializers.ChoiceField(choices=COLORS, required=False, allow_blank=True)

    def validate_is_primary(self, value):
        if not value:
            raise serializers.ValidationError("Choose another image as the main image instead.")
        return value

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide alt_text, is_primary or color.")
        return attrs


class ProductImageSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    thumbnail = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ("id", "image", "thumbnail", "width", "height", "alt_text", "color", "is_primary", "created_at")
        read_only_fields = fields

    def get_image(self, product_image):
        return resolve_image_url(product_image.image, self.context.get("request"))

    def get_thumbnail(self, product_image):
        return resolve_image_url(product_image.thumbnail or product_image.image, self.context.get("request"))
