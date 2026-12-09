from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.models import Category
from src.products_app.services.category_service import CategoryService


class CategoryInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    is_active = serializers.BooleanField(required=False)

    def validate(self, attrs):
        if self.partial and not attrs:
            raise serializers.ValidationError("Provide at least one category field to update.")
        return attrs


BULK_CATEGORY_LIMIT = 100


class BulkCategoryInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    categories = CategoryInputSerializer(many=True, allow_empty=False, max_length=BULK_CATEGORY_LIMIT)

    def validate_categories(self, items):
        seen = set()
        duplicates = []
        for item in items:
            key = item["name"].lower()
            if key in seen and item["name"] not in duplicates:
                duplicates.append(item["name"])
            seen.add(key)
        if duplicates:
            raise serializers.ValidationError(f"Each name must appear only once. Repeated: {', '.join(duplicates)}.")
        return items


class CategoryListQuerySerializer(serializers.Serializer):
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)


class CategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description")
        read_only_fields = fields


class AdminCategorySerializer(CategorySerializer):

    class Meta(CategorySerializer.Meta):
        fields = (*CategorySerializer.Meta.fields, "is_active", "created_at", "updated_at")
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["product_count"], data["available_product_count"] = CategoryService().product_counts(instance)
        return data
