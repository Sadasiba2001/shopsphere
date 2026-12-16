from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.catalog_cache import cached_catalog_data
from src.common.controller_responses import item_response, paginated_data, validated_query
from src.common.responses import success_response
from src.products_app.serializers.product_serializer import (
    ManagedProductSerializer,
    ProductCardSerializer,
    ProductCreateSerializer,
    ProductListQuerySerializer,
    ProductSearchQuerySerializer,
    ProductSerializer,
)
from src.products_app.services.catalog_service import CatalogService
from src.products_app.services.product_service import ProductService
from src.users_app.permissions import IsSeller

PRODUCTS_RETRIEVED_MESSAGE = "Products retrieved successfully."


def product_cards_response(request, view, list_products):
    data = cached_catalog_data(
        "product_list",
        request,
        lambda: paginated_data(request, view, list_products(), ProductCardSerializer),
    )
    return success_response(PRODUCTS_RETRIEVED_MESSAGE, data)


class ProductCollectionController(APIView):

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsSeller()]
        return [AllowAny()]

    def get(self, request):
        filters = validated_query(ProductListQuerySerializer, request)
        return product_cards_response(request, self, lambda: CatalogService().list_product_cards(filters))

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
        return product_cards_response(request, self, lambda: CatalogService().list_product_cards(filters))


class ProductDetailController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        data = cached_catalog_data(
            "product_detail",
            request,
            lambda: {
                "product": ProductSerializer(CatalogService().get_product(slug), context={"request": request}).data,
            },
        )
        return success_response("Product retrieved successfully.", data)


class CategoryProductListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        filters = validated_query(ProductListQuerySerializer, request)
        return product_cards_response(request, self, lambda: CatalogService().list_category_products(slug, filters))


class ShopProductListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        filters = validated_query(ProductListQuerySerializer, request)
        return product_cards_response(request, self, lambda: CatalogService().list_shop_products(slug, filters))
