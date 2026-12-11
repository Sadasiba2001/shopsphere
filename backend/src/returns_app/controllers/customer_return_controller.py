from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.common.responses import success_response
from src.common.throttling import client_throttle
from src.returns_app.serializers.return_serializer import (
    ItemReturnStateSerializer,
    ReturnCreateSerializer,
    ReturnListQuerySerializer,
    ReturnSerializer,
)
from src.returns_app.services.customer_return_service import CustomerReturnService
from src.users_app.permissions import IsCustomer


class CustomerReturnCollectionController(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [client_throttle("return_request", methods=("POST",))]

    def get(self, request):
        filters = validated_query(ReturnListQuerySerializer, request)
        returns = CustomerReturnService().list_my_returns(request.user, filters.get("status"))
        return paginated_response(request, self, returns, ReturnSerializer, "Returns retrieved successfully.")

    def post(self, request):
        data = validated_body(ReturnCreateSerializer, request)
        return_request = CustomerReturnService().request_return(request.user, **data)
        return item_response(
            request,
            "return_request",
            return_request,
            ReturnSerializer,
            "Return requested.",
            status.HTTP_201_CREATED,
        )


class CustomerReturnDetailController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, return_id):
        return_request = CustomerReturnService().get_my_return(request.user, return_id)
        return item_response(request, "return_request", return_request, ReturnSerializer, "Return retrieved successfully.")


class CustomerReturnCancelController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, return_id):
        return_request = CustomerReturnService().cancel_return(request.user, return_id)
        return item_response(request, "return_request", return_request, ReturnSerializer, "Return request cancelled.")


class CustomerOrderReturnsController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, order_id):
        states = CustomerReturnService().list_item_states(request.user, order_id)
        return success_response(
            "Return options retrieved successfully.",
            {"items": ItemReturnStateSerializer(states, many=True).data},
        )
