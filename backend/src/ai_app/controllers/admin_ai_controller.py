from rest_framework.views import APIView

from src.ai_app.serializers.ai_request_serializers import BusinessInsightsRequestSerializer
from src.ai_app.services.business_insights_service import BusinessInsightsService
from src.ai_app.throttling import request_ai_service
from src.common.controller_responses import validated_body
from src.common.responses import success_response
from src.users_app.permissions import IsAdmin


class BusinessInsightsController(APIView):
    permission_classes = [IsAdmin]
    throttle_classes = []

    def post(self, request):
        data = validated_body(BusinessInsightsRequestSerializer, request)
        ai_service = request_ai_service(request, self, "ai_insights")
        insights = BusinessInsightsService(ai_service).generate(data["period_days"], data["focus"])
        return success_response("Business insights generated.", {"insights": insights})
