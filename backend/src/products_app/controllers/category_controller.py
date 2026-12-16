from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.catalog_cache import cached_catalog_data
from src.common.controller_responses import (
    item_response,
    paginated_response,
    validated_body,
    validated_query,
)
from src.common.responses import success_response
from src.products_app.serializers.category_serializer import (
    AdminCategoryDetailSerializer,
    AdminCategoryListQuerySerializer,
    AdminCategorySerializer,
    BulkCategoryDeleteSerializer,
    BulkCategoryInputSerializer,
    CategoryDeletionSerializer,
    CategoryDetailSerializer,
    CategoryInputSerializer,
    CategoryListQuerySerializer,
    CategoryNodeSerializer,
    CategoryProductMoveSerializer,
)
from src.products_app.services.category_service import CategoryService
from src.users_app.permissions import IsAdmin

CATEGORIES_RETRIEVED_MESSAGE = "Categories retrieved successfully."
CATEGORY_RETRIEVED_MESSAGE = "Category retrieved successfully."


def deletion_response(message, deletion):
    count = deletion.unassigned_product_count
    if count:
        message = f"{message} {count} {'product is' if count == 1 else 'products are'} now unassigned."
    return success_response(message, CategoryDeletionSerializer(deletion).data)


class CategoryListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        filters = validated_query(CategoryListQuerySerializer, request)
        data = cached_catalog_data(
            "categories",
            request,
            lambda: {
                "categories": CategoryNodeSerializer(
                    CategoryService().list_visible_categories(filters),
                    many=True,
                ).data,
            },
        )
        return success_response(CATEGORIES_RETRIEVED_MESSAGE, data)


class CategoryDetailController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        data = cached_catalog_data(
            "categories",
            request,
            lambda: {
                "category": CategoryDetailSerializer(
                    CategoryService().get_visible_category_by_slug(slug),
                    context={"request": request},
                ).data,
            },
        )
        return success_response(CATEGORY_RETRIEVED_MESSAGE, data)


class AdminCategoryCollectionController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminCategoryListQuerySerializer, request)
        categories = CategoryService().list_categories(filters)
        return paginated_response(request, self, categories, AdminCategorySerializer, CATEGORIES_RETRIEVED_MESSAGE)

    def post(self, request):
        serializer = CategoryInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = CategoryService().create_category(serializer.validated_data)
        return item_response(
            request,
            "category",
            category,
            AdminCategorySerializer,
            "Category created successfully.",
            status.HTTP_201_CREATED,
        )


class AdminCategoryTreeController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        categories = CategoryService().list_category_tree()
        return success_response(
            CATEGORIES_RETRIEVED_MESSAGE,
            {"categories": AdminCategorySerializer(categories, many=True).data},
        )


class AdminCategoryBulkController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        serializer = BulkCategoryInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        categories = CategoryService().create_categories(serializer.validated_data["categories"])
        return success_response(
            f"{len(categories)} categories created successfully.",
            {
                "count": len(categories),
                "categories": AdminCategorySerializer(categories, many=True, context={"request": request}).data,
            },
            status.HTTP_201_CREATED,
        )


class AdminCategoryBulkDeleteController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        data = validated_body(BulkCategoryDeleteSerializer, request)
        deletion = CategoryService().delete_categories(data["categories"])
        count = len(deletion.deleted_category_ids)
        noun = "category" if count == 1 else "categories"
        return deletion_response(f"{count} {noun} deleted successfully.", deletion)


class AdminCategoryDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, category_id):
        category = CategoryService().get_category(category_id)
        return item_response(request, "category", category, AdminCategoryDetailSerializer, CATEGORY_RETRIEVED_MESSAGE)

    def patch(self, request, category_id):
        serializer = CategoryInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category = CategoryService().update_category(category_id, serializer.validated_data)
        return item_response(
            request,
            "category",
            category,
            AdminCategoryDetailSerializer,
            "Category updated successfully.",
        )

    def delete(self, request, category_id):
        deletion = CategoryService().delete_category(category_id)
        return deletion_response("Category deleted successfully.", deletion)


class AdminCategoryProductMoveController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, category_id):
        data = validated_body(CategoryProductMoveSerializer, request)
        moved = CategoryService().move_products(category_id, data["category"], data.get("products"))
        noun = "product" if moved == 1 else "products"
        return success_response(f"{moved} {noun} moved successfully.", {"moved": moved})
