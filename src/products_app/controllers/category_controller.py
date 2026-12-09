from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_query
from src.common.responses import success_response
from src.products_app.serializers.category_serializer import (
    AdminCategorySerializer,
    BulkCategoryInputSerializer,
    CategoryInputSerializer,
    CategoryListQuerySerializer,
    CategorySerializer,
)
from src.products_app.services.category_service import CategoryService
from src.users_app.permissions import IsAdmin

CATEGORIES_RETRIEVED_MESSAGE = "Categories retrieved successfully."


class CategoryListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = CategoryService().list_active_categories()
        return success_response(
            CATEGORIES_RETRIEVED_MESSAGE,
            {"categories": CategorySerializer(categories, many=True).data},
        )


class AdminCategoryCollectionController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        query = validated_query(CategoryListQuerySerializer, request)
        categories = CategoryService().list_categories(query["is_active"])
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
        return item_response(request, "category", category, AdminCategorySerializer, "Category retrieved successfully.")

    def patch(self, request, category_id):
        serializer = CategoryInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category = CategoryService().update_category(category_id, serializer.validated_data)
        return item_response(request, "category", category, AdminCategorySerializer, "Category updated successfully.")
