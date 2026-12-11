from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.payments_app.models import RefundStatus
from src.returns_app.serializers.return_serializer import (
    AdminReturnListQuerySerializer,
    AdminReturnSerializer,
    ReturnCompleteSerializer,
    ReturnNoteSerializer,
    ReturnRejectSerializer,
)
from src.returns_app.services.admin_return_service import AdminReturnService
from src.returns_app.services.return_policy import APPROVE, REJECT
from src.users_app.permissions import IsAdmin

REFUND_MESSAGES = {
    RefundStatus.PROCESSED: "The refund was sent.",
    RefundStatus.PENDING: "The refund is in progress.",
    RefundStatus.FAILED: "The refund failed. Try it again.",
    None: "There was nothing left to refund.",
}


class AdminReturnListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminReturnListQuerySerializer, request)
        returns = AdminReturnService().list_returns(filters)
        return paginated_response(request, self, returns, AdminReturnSerializer, "Returns retrieved successfully.")


class AdminReturnDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, return_id):
        return_request = AdminReturnService().get_return(return_id)
        return item_response(
            request,
            "return_request",
            return_request,
            AdminReturnSerializer,
            "Return retrieved successfully.",
        )


class AdminReturnDecisionController(APIView):
    permission_classes = [IsAdmin]
    transition = None
    body_serializer = None
    success_message = None

    def post(self, request, return_id):
        data = validated_body(self.body_serializer, request)
        return_request = AdminReturnService().decide(request.user, return_id, self.transition, data["note"])
        return item_response(request, "return_request", return_request, AdminReturnSerializer, self.success_message)


class AdminReturnApproveController(AdminReturnDecisionController):
    transition = APPROVE
    body_serializer = ReturnNoteSerializer
    success_message = "Return approved."


class AdminReturnRejectController(AdminReturnDecisionController):
    transition = REJECT
    body_serializer = ReturnRejectSerializer
    success_message = "Return rejected."


class AdminReturnCompleteController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, return_id):
        data = validated_body(ReturnCompleteSerializer, request)
        return_request = AdminReturnService().complete(request.user, return_id, **data)
        message = f"Return completed. {REFUND_MESSAGES[return_request.refund_status]}"
        return item_response(request, "return_request", return_request, AdminReturnSerializer, message)


class AdminReturnRefundController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, return_id):
        return_request = AdminReturnService().send_refund(request.user, return_id)
        message = REFUND_MESSAGES[return_request.refund_status]
        return item_response(request, "return_request", return_request, AdminReturnSerializer, message)
