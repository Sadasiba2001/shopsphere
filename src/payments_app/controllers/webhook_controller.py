from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.responses import success_response
from src.payments_app.services.webhook_service import RazorpayWebhookService

SIGNATURE_HEADER = "X-Razorpay-Signature"
EVENT_ID_HEADER = "X-Razorpay-Event-Id"


class RazorpayWebhookController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        outcome = RazorpayWebhookService().handle(
            request.body,
            request.headers.get(SIGNATURE_HEADER, ""),
            request.headers.get(EVENT_ID_HEADER, ""),
        )
        return success_response("Webhook received.", {"outcome": outcome})
