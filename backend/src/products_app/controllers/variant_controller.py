from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.controller_responses import item_response, validated_body
from src.common.responses import success_response
from src.products_app.option_choices import COLOR_SWATCHES, SIZE_GROUPS
from src.products_app.serializers.product_serializer import ManagedProductSerializer
from src.products_app.serializers.product_variant_serializer import VariantAddSerializer
from src.products_app.services.seller_variant_service import SellerVariantService
from src.users_app.permissions import IsSeller

REMOVED_MESSAGE = "Option removed."
KEPT_MESSAGE = "Option turned off. It has order or stock history, so its records are kept."


def variant_response(request, message, product, status_code=status.HTTP_200_OK):
    return item_response(request, "product", product, ManagedProductSerializer, message, status_code)


class OptionChoicesController(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return success_response(
            "Sizes and colours retrieved successfully.",
            {
                "size_groups": [{"name": name, "sizes": sizes} for name, sizes in SIZE_GROUPS],
                "colors": [{"name": name, "swatch": swatch} for name, swatch in COLOR_SWATCHES.items()],
            },
        )


class SellerVariantListController(APIView):
    permission_classes = [IsSeller]

    def post(self, request, product_id):
        data = validated_body(VariantAddSerializer, request)
        product = SellerVariantService().add(request.user, product_id, data["options"])
        return variant_response(request, "Options added.", product, status.HTTP_201_CREATED)


class SellerVariantDetailController(APIView):
    permission_classes = [IsSeller]

    def delete(self, request, product_id, variant_id):
        product, is_deleted = SellerVariantService().remove(request.user, product_id, variant_id)
        return variant_response(request, REMOVED_MESSAGE if is_deleted else KEPT_MESSAGE, product)


class SellerVariantActivationController(APIView):
    permission_classes = [IsSeller]
    is_active = None
    success_message = None

    def post(self, request, product_id, variant_id):
        product = SellerVariantService().set_active(request.user, product_id, variant_id, self.is_active)
        return variant_response(request, self.success_message, product)


class SellerVariantActivateController(SellerVariantActivationController):
    is_active = True
    success_message = "Option turned on."


class SellerVariantDeactivateController(SellerVariantActivationController):
    is_active = False
    success_message = "Option turned off."
