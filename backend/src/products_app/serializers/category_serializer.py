from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.models import MAX_CATEGORY_LEVEL, Category
from src.products_app.services.category_service import CategoryService


class CategoryInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    is_active = serializers.BooleanField(required=False)
    parent = serializers.IntegerField(required=False, allow_null=True, min_value=1)

    def validate(self, attrs):
        if self.partial and not attrs:
            raise serializers.ValidationError("Provide at least one category field to update.")
        return attrs


BULK_CATEGORY_LIMIT = 100
BULK_DELETE_LIMIT = 500
PRODUCT_MOVE_LIMIT = 500


class BulkCategoryInputSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    categories = CategoryInputSerializer(many=True, allow_empty=False, max_length=BULK_CATEGORY_LIMIT)

    def validate_categories(self, items):
        seen = set()
        duplicates = []
        for item in items:
            key = (item.get("parent"), item["name"].lower())
            if key in seen and item["name"] not in duplicates:
                duplicates.append(item["name"])
            seen.add(key)
        if duplicates:
            raise serializers.ValidationError(f"Each name must appear only once. Repeated: {', '.join(duplicates)}.")
        return items


class BulkCategoryDeleteSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    categories = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
        max_length=BULK_DELETE_LIMIT,
    )

    def validate_categories(self, category_ids):
        return list(dict.fromkeys(category_ids))


class CategoryDeletionSerializer(serializers.Serializer):
    deleted_category_ids = serializers.ListField(child=serializers.IntegerField(), read_only=True)
    unassigned_product_count = serializers.IntegerField(read_only=True)


class CategoryProductMoveSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    category = serializers.IntegerField(min_value=1)
    products = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        allow_empty=False,
        max_length=PRODUCT_MOVE_LIMIT,
    )


class CategoryFilterSerializer(serializers.Serializer):
    level = serializers.IntegerField(required=False, min_value=1, max_value=MAX_CATEGORY_LEVEL)
    parent = serializers.IntegerField(required=False, min_value=1)


class CategoryListQuerySerializer(CategoryFilterSerializer):
    is_leaf = serializers.BooleanField(required=False, allow_null=True, default=None)


class AdminCategoryListQuerySerializer(CategoryFilterSerializer):
    search = serializers.CharField(required=False, max_length=100)
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)


class CategoryPathSerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = ("id", "name", "slug")
        read_only_fields = fields


class CategorySerializer(serializers.ModelSerializer):
    path = CategoryPathSerializer(source="lineage", many=True, read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "parent", "level", "path")
        read_only_fields = fields


class CategoryNodeSerializer(CategorySerializer):
    is_leaf = serializers.SerializerMethodField()

    class Meta(CategorySerializer.Meta):
        fields = (*CategorySerializer.Meta.fields, "is_leaf")
        read_only_fields = fields

    def get_is_leaf(self, category):
        return not category.has_children


class CategoryDetailSerializer(CategoryNodeSerializer):
    children = serializers.SerializerMethodField()

    class Meta(CategoryNodeSerializer.Meta):
        fields = (*CategoryNodeSerializer.Meta.fields, "children")
        read_only_fields = fields

    def get_children(self, category):
        children = CategoryService().list_visible_categories({"parent": category.id})
        return CategoryNodeSerializer(children, many=True, context=self.context).data


class AdminCategorySerializer(CategorySerializer):
    is_leaf = serializers.SerializerMethodField()
    child_count = serializers.IntegerField(read_only=True)
    product_count = serializers.IntegerField(read_only=True)
    available_product_count = serializers.IntegerField(read_only=True)

    class Meta(CategorySerializer.Meta):
        fields = (
            *CategorySerializer.Meta.fields,
            "is_leaf",
            "is_active",
            "is_visible",
            "child_count",
            "product_count",
            "available_product_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_is_leaf(self, category):
        return category.child_count == 0


class AdminCategoryDetailSerializer(AdminCategorySerializer):
    deletion_blockers = serializers.SerializerMethodField()

    class Meta(AdminCategorySerializer.Meta):
        fields = (*AdminCategorySerializer.Meta.fields, "deletion_blockers")
        read_only_fields = fields

    def get_deletion_blockers(self, category):
        return CategoryService().deletion_blockers(category)
