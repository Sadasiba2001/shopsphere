from rest_framework import status
from rest_framework.views import APIView

from src.common.responses import success_response
from src.products_app.controllers.responses import item_response, paginated_response, validated_query
from src.products_app.serializers.product_image_serializer import (
    ProductImageSerializer,
    ProductImageUploadSerializer,
)
from src.products_app.serializers.product_serializer import (
    ManagedProductSerializer,
    ProductInputSerializer,
    SellerProductListQuerySerializer,
)
from src.products_app.services.product_image_service import ProductImageService
from src.products_app.services.product_service import ProductService
from src.users_app.permissions import IsSeller


def product_response(request, message, product):
    return item_response(request, "product", product, ManagedProductSerializer, message)


class SellerProductListController(APIView):
    permission_classes = [IsSeller]

    def get(self, request):
        filters = validated_query(SellerProductListQuerySerializer, request)
        products = ProductService().list_my_products(request.user, filters)
        return paginated_response(
            request,
            self,
            products,
            ManagedProductSerializer,
            "Products retrieved successfully.",
        )


class SellerProductDetailController(APIView):
    permission_classes = [IsSeller]

    def get(self, request, product_id):
        product = ProductService().get_my_product(request.user, product_id)
        return product_response(request, "Product retrieved successfully.", product)

    def patch(self, request, product_id):
        serializer = ProductInputSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        product = ProductService().update_my_product(request.user, product_id, serializer.validated_data)
        return product_response(request, "Product updated successfully.", product)


class SellerProductActivationController(APIView):
    permission_classes = [IsSeller]
    is_active = None
    success_message = None

    def post(self, request, product_id):
        product = ProductService().set_my_product_active(request.user, product_id, self.is_active)
        return product_response(request, self.success_message, product)


class SellerProductActivateController(SellerProductActivationController):
    is_active = True
    success_message = "Product activated."


class SellerProductDeactivateController(SellerProductActivationController):
    is_active = False
    success_message = "Product deactivated."


class SellerProductImageListController(APIView):
    permission_classes = [IsSeller]

    def post(self, request, product_id):
        serializer = ProductImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        image = ProductImageService().add_image(request.user, product_id, **serializer.validated_data)
        return item_response(
            request,
            "image",
            image,
            ProductImageSerializer,
            "Image uploaded successfully.",
            status.HTTP_201_CREATED,
        )


class SellerProductImageDetailController(APIView):
    permission_classes = [IsSeller]

    def delete(self, request, product_id, image_id):
        ProductImageService().remove_image(request.user, product_id, image_id)
        return success_response("Image removed successfully.")
