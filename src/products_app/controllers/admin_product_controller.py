from rest_framework.views import APIView

from src.products_app.controllers.responses import item_response, paginated_response, validated_query
from src.products_app.serializers.product_serializer import (
    AdminProductListQuerySerializer,
    ManagedProductSerializer,
)
from src.products_app.services.admin_product_service import AdminProductService
from src.users_app.permissions import IsAdmin


def admin_product_response(request, message, product):
    return item_response(request, "product", product, ManagedProductSerializer, message)


class AdminProductListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminProductListQuerySerializer, request)
        products = AdminProductService().list_products(filters)
        return paginated_response(
            request,
            self,
            products,
            ManagedProductSerializer,
            "Products retrieved successfully.",
        )


class AdminProductDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, product_id):
        product = AdminProductService().get_product(product_id)
        return admin_product_response(request, "Product retrieved successfully.", product)


class AdminProductActivationController(APIView):
    permission_classes = [IsAdmin]
    is_active = None
    success_message = None

    def post(self, request, product_id):
        product = AdminProductService().set_product_active(product_id, self.is_active)
        return admin_product_response(request, self.success_message, product)


class AdminProductActivateController(AdminProductActivationController):
    is_active = True
    success_message = "Product activated."


class AdminProductDeactivateController(AdminProductActivationController):
    is_active = False
    success_message = "Product deactivated."
