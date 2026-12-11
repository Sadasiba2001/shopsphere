from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_query
from src.products_app.serializers.product_serializer import (
    ManagedProductSerializer,
    ProductCreateSerializer,
    ProductListQuerySerializer,
    ProductSearchQuerySerializer,
    ProductSerializer,
)
from src.products_app.services.catalog_service import CatalogService
from src.products_app.services.product_service import ProductService
from src.users_app.permissions import IsSeller

PRODUCTS_RETRIEVED_MESSAGE = "Products retrieved successfully."


class ProductCollectionController(APIView):

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsSeller()]
        return [AllowAny()]

    def get(self, request):
        filters = validated_query(ProductListQuerySerializer, request)
        products = CatalogService().list_products(filters)
        return paginated_response(request, self, products, ProductSerializer, PRODUCTS_RETRIEVED_MESSAGE)

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = ProductService().create_product(request.user, serializer.validated_data)
        return item_response(
            request,
            "product",
            product,
            ManagedProductSerializer,
            "Product created successfully.",
            status.HTTP_201_CREATED,
        )


class ProductSearchController(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        filters = validated_query(ProductSearchQuerySerializer, request)
        products = CatalogService().list_products(filters)
        return paginated_response(request, self, products, ProductSerializer, PRODUCTS_RETRIEVED_MESSAGE)


class ProductDetailController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        product = CatalogService().get_product(slug)
        return item_response(request, "product", product, ProductSerializer, "Product retrieved successfully.")


class CategoryProductListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        filters = validated_query(ProductListQuerySerializer, request)
        products = CatalogService().list_category_products(slug, filters)
        return paginated_response(request, self, products, ProductSerializer, PRODUCTS_RETRIEVED_MESSAGE)


class ShopProductListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        filters = validated_query(ProductListQuerySerializer, request)
        products = CatalogService().list_shop_products(slug, filters)
        return paginated_response(request, self, products, ProductSerializer, PRODUCTS_RETRIEVED_MESSAGE)
