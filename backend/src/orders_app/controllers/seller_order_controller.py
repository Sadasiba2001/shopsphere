from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.orders_app.serializers.order_serializer import (
    SellerCancelItemsSerializer,
    SellerOrderListQuerySerializer,
    SellerOrderSerializer,
)
from src.orders_app.services.seller_order_service import SellerOrderService
from src.users_app.permissions import IsSeller


class SellerOrderListController(APIView):
    permission_classes = [IsSeller]

    def get(self, request):
        query = validated_query(SellerOrderListQuerySerializer, request)
        orders = SellerOrderService().list_my_orders(request.user, query.get("status"), query.get("ordering"))
        return paginated_response(request, self, orders, SellerOrderSerializer, "Orders retrieved successfully.")


class SellerOrderDetailController(APIView):
    permission_classes = [IsSeller]

    def get(self, request, order_id):
        order = SellerOrderService().get_my_order(request.user, order_id)
        return item_response(request, "order", order, SellerOrderSerializer, "Order retrieved successfully.")


class SellerOrderTransitionController(APIView):
    permission_classes = [IsSeller]
    order_action = None

    def post(self, request, order_id):
        order = SellerOrderService().update_my_items(request.user, order_id, self.order_action)
        return item_response(request, "order", order, SellerOrderSerializer, "Order items updated.")


class SellerOrderCancelController(APIView):
    permission_classes = [IsSeller]

    def post(self, request, order_id):
        data = validated_body(SellerCancelItemsSerializer, request)
        order = SellerOrderService().cancel_my_items(request.user, order_id, data["reason"], data.get("item_ids"))
        return item_response(request, "order", order, SellerOrderSerializer, "Order items cancelled.")
