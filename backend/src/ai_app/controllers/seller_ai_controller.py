from rest_framework.views import APIView

from src.ai_app.serializers.ai_request_serializers import ProductDescriptionRequestSerializer
from src.ai_app.services.product_description_service import ProductDescriptionService
from src.ai_app.throttling import request_ai_service
from src.common.controller_responses import validated_body
from src.common.responses import success_response
from src.users_app.permissions import IsSeller

REVIEW_NOTICE = "AI-generated draft. Check every detail before using it; nothing has been saved to your product."


class ProductDescriptionController(APIView):
    permission_classes = [IsSeller]
    throttle_classes = []

    def post(self, request):
        data = validated_body(ProductDescriptionRequestSerializer, request)
        ai_service = request_ai_service(request, self, "ai_description")
        generated = ProductDescriptionService(ai_service).generate(request.user, data)
        return success_response(
            "Product description generated.",
            {"generated": generated, "published": False, "notice": REVIEW_NOTICE},
        )
