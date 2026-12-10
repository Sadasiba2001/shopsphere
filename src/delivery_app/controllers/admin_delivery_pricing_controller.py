from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body
from src.delivery_app.serializers.delivery_pricing_serializer import (
    DeliveryPricingInputSerializer,
    DeliveryPricingSerializer,
)
from src.delivery_app.services.delivery_pricing_service import DeliveryPricingService
from src.users_app.permissions import IsAdmin


class AdminDeliveryPricingController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        changes = DeliveryPricingService().list_changes()
        return paginated_response(
            request,
            self,
            changes,
            DeliveryPricingSerializer,
            "Delivery pricing retrieved successfully.",
        )

    def post(self, request):
        data = validated_body(DeliveryPricingInputSerializer, request)
        pricing = DeliveryPricingService().set_pricing(request.user, **data)
        return item_response(
            request,
            "pricing",
            pricing,
            DeliveryPricingSerializer,
            "Delivery pricing updated.",
            status.HTTP_201_CREATED,
        )
