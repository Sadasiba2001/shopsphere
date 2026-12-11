from rest_framework.views import APIView

from src.common.controller_responses import item_response, validated_query
from src.common.responses import success_response
from src.notifications_app.serializers.email_queue_serializer import (
    DeadLetterQuerySerializer,
    DeadLetterSerializer,
    EmailQueueStatusSerializer,
)
from src.notifications_app.services.email_queue_admin_service import EmailQueueAdminService
from src.users_app.permissions import IsAdmin


class AdminEmailQueueController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        status = EmailQueueAdminService().status()
        return item_response(request, "queue", status, EmailQueueStatusSerializer, "Email queue status retrieved.")


class AdminDeadLetterController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        query = validated_query(DeadLetterQuerySerializer, request)
        letters = EmailQueueAdminService().dead_letters(query["limit"])
        return success_response(
            "Dead-lettered emails retrieved.",
            {"dead_letters": DeadLetterSerializer(letters, many=True).data},
        )
