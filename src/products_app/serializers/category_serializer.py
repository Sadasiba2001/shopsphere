from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.models import Category


class CategoryInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    is_active = serializers.BooleanField(required=False)

    def validate(self, attrs):
        if self.partial and not attrs:
            raise serializers.ValidationError("Provide at least one category field to update.")
        return attrs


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
