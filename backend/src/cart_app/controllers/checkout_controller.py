from rest_framework.views import APIView

from src.cart_app.serializers.checkout_serializer import (
    CheckoutPreviewInputSerializer,
    CheckoutPreviewSerializer,
)
from src.cart_app.services.checkout_service import CheckoutService
from src.common.controller_responses import item_response, validated_body
from src.users_app.permissions import IsCustomer


class CheckoutPreviewController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        data = validated_body(CheckoutPreviewInputSerializer, request)
        preview = CheckoutService().preview(request.user, **data)
        return item_response(request, "checkout", preview, CheckoutPreviewSerializer, "Checkout summary prepared.")
