from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.common.throttling import client_throttle
from src.payments_app.serializers.payment_serializer import (
    CustomerPaymentListQuerySerializer,
    InitiatePaymentSerializer,
    PaymentCheckoutSerializer,
    PaymentFailureSerializer,
    PaymentSerializer,
    VerifyPaymentSerializer,
)
from src.payments_app.services.payment_callback_service import PaymentCallbackService
from src.payments_app.services.payment_initiation_service import PaymentInitiationService
from src.payments_app.services.payment_query_service import PaymentQueryService
from src.payments_app.services.payment_sync_service import PaymentSyncService
from src.users_app.permissions import IsCustomer


class CustomerPaymentListController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        filters = validated_query(CustomerPaymentListQuerySerializer, request)
        payments = PaymentQueryService().list_my_payments(request.user, filters)
        return paginated_response(request, self, payments, PaymentSerializer, "Payments retrieved successfully.")


class CustomerPaymentDetailController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, payment_id):
        payment = PaymentQueryService().get_my_payment(request.user, payment_id)
        return item_response(request, "payment", payment, PaymentSerializer, "Payment retrieved successfully.")


class CustomerPaymentInitiateController(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [client_throttle("payment_initiate")]

    def post(self, request):
        data = validated_body(InitiatePaymentSerializer, request)
        checkout = PaymentInitiationService().initiate(request.user, data["order_id"])
        status_code = status.HTTP_201_CREATED if checkout.created else status.HTTP_200_OK
        return item_response(
            request,
            "payment",
            checkout,
            PaymentCheckoutSerializer,
            "Payment initiated successfully.",
            status_code,
        )


class CustomerPaymentVerifyController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        data = validated_body(VerifyPaymentSerializer, request)
        payment = PaymentCallbackService().verify(
            request.user,
            data["razorpay_order_id"],
            data["razorpay_payment_id"],
            data["razorpay_signature"],
        )
        return item_response(request, "payment", payment, PaymentSerializer, "Payment verification completed.")


class CustomerPaymentFailureController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        data = validated_body(PaymentFailureSerializer, request)
        payment = PaymentCallbackService().report_failure(
            request.user,
            data["razorpay_order_id"],
            data["razorpay_payment_id"],
        )
        return item_response(request, "payment", payment, PaymentSerializer, "Payment status updated.")


class CustomerPaymentSyncController(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [client_throttle("payment_sync")]

    def post(self, request, payment_id):
        payment = PaymentSyncService().sync_my_payment(request.user, payment_id)
        return item_response(request, "payment", payment, PaymentSerializer, "Payment status updated.")
