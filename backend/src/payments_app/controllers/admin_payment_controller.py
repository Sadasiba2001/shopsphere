from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.payments_app.serializers.payment_serializer import (
    AdminPaymentListQuerySerializer,
    AdminPaymentSerializer,
    AdminRefundSerializer,
    CreateRefundSerializer,
)
from src.payments_app.services.payment_query_service import PaymentQueryService
from src.payments_app.services.payment_sync_service import PaymentSyncService
from src.payments_app.services.refund_service import RefundService
from src.users_app.permissions import IsAdmin


class AdminPaymentListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminPaymentListQuerySerializer, request)
        payments = PaymentQueryService().list_payments(filters)
        return paginated_response(request, self, payments, AdminPaymentSerializer, "Payments retrieved successfully.")


class AdminPaymentDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, payment_id):
        payment = PaymentQueryService().get_payment(payment_id)
        return item_response(request, "payment", payment, AdminPaymentSerializer, "Payment retrieved successfully.")


class AdminRefundCreateController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        data = validated_body(CreateRefundSerializer, request)
        refund = RefundService().create_refund(request.user, data["payment_id"], data.get("amount"), data["reason"])
        return item_response(
            request,
            "refund",
            refund,
            AdminRefundSerializer,
            "Refund requested successfully.",
            status.HTTP_201_CREATED,
        )


class AdminPaymentSyncController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, payment_id):
        payment = PaymentSyncService().sync_payment(payment_id)
        return item_response(request, "payment", payment, AdminPaymentSerializer, "Payment status updated.")


class AdminRefundRetryController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, refund_id):
        refund = RefundService().retry_refund(request.user, refund_id)
        return item_response(
            request,
            "refund",
            refund,
            AdminRefundSerializer,
            "Refund requested successfully.",
            status.HTTP_201_CREATED,
        )


class AdminRefundSyncController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, refund_id):
        refund = RefundService().sync_refund(refund_id)
        return item_response(request, "refund", refund, AdminRefundSerializer, "Refund status updated.")
