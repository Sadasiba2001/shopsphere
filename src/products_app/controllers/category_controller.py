from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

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
    BulkCategoryInputSerializer,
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


class CategoryListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        filters = validated_query(CategoryListQuerySerializer, request)
        categories = CategoryService().list_visible_categories(filters)
        return success_response(
            CATEGORIES_RETRIEVED_MESSAGE,
            {"categories": CategoryNodeSerializer(categories, many=True).data},
        )


class CategoryDetailController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        category = CategoryService().get_visible_category_by_slug(slug)
        return item_response(request, "category", category, CategoryDetailSerializer, CATEGORY_RETRIEVED_MESSAGE)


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
        CategoryService().delete_category(category_id)
        return success_response("Category deleted successfully.")


class AdminCategoryProductMoveController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, category_id):
        data = validated_body(CategoryProductMoveSerializer, request)
        moved = CategoryService().move_products(category_id, data["category"], data.get("products"))
        noun = "product" if moved == 1 else "products"
        return success_response(f"{moved} {noun} moved successfully.", {"moved": moved})
