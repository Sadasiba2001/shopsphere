from rest_framework.views import APIView

from src.cart_app.serializers.checkout_serializer import (
    CheckoutPreviewInputSerializer,
    CheckoutPreviewSerializer,
)
from src.cart_app.services.checkout_service import CheckoutService
from src.common.controller_responses import item_response
from src.users_app.permissions import IsCustomer


class CheckoutPreviewController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = CheckoutPreviewInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        preview = CheckoutService().preview(request.user, serializer.validated_data["address_id"])
        return item_response(request, "checkout", preview, CheckoutPreviewSerializer, "Checkout summary prepared.")
