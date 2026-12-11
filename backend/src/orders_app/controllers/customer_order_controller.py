from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.common.throttling import client_throttle
from src.orders_app.serializers.order_serializer import (
    CancelOrderSerializer,
    OrderListQuerySerializer,
    OrderSerializer,
    OrderTrackingSerializer,
    PlaceOrderSerializer,
)
from src.orders_app.services.customer_order_service import CustomerOrderService
from src.orders_app.services.order_placement_service import OrderPlacementService
from src.users_app.permissions import IsCustomer


class CustomerOrderCollectionController(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [client_throttle("order_create", methods=("POST",))]

    def get(self, request):
        query = validated_query(OrderListQuerySerializer, request)
        orders = CustomerOrderService().list_my_orders(request.user, query.get("status"))
        return paginated_response(request, self, orders, OrderSerializer, "Orders retrieved successfully.")

    def post(self, request):
        data = validated_body(PlaceOrderSerializer, request)
        order = OrderPlacementService().place_order(request.user, **data)
        return item_response(request, "order", order, OrderSerializer, "Order placed successfully.", status.HTTP_201_CREATED)


class CustomerOrderDetailController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, order_id):
        order = CustomerOrderService().get_my_order(request.user, order_id)
        return item_response(request, "order", order, OrderSerializer, "Order retrieved successfully.")


class CustomerOrderCancelController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, order_id):
        data = validated_body(CancelOrderSerializer, request)
        order = CustomerOrderService().cancel_my_order(request.user, order_id, data["reason"])
        return item_response(request, "order", order, OrderSerializer, "Order cancelled.")


class CustomerOrderItemCancelController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, order_id, item_id):
        data = validated_body(CancelOrderSerializer, request)
        order = CustomerOrderService().cancel_my_order(request.user, order_id, data["reason"], [item_id])
        return item_response(request, "order", order, OrderSerializer, "Item cancelled.")


class CustomerOrderTrackingController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, order_id):
        order = CustomerOrderService().get_my_order(request.user, order_id)
        return item_response(request, "tracking", order, OrderTrackingSerializer, "Order tracking retrieved successfully.")
