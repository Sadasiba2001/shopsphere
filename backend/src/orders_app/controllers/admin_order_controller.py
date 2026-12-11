from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_query
from src.orders_app.serializers.order_serializer import AdminOrderListQuerySerializer, AdminOrderSerializer
from src.orders_app.services.admin_order_service import AdminOrderService
from src.users_app.permissions import IsAdmin


class AdminOrderListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminOrderListQuerySerializer, request)
        orders = AdminOrderService().list_orders(filters)
        return paginated_response(request, self, orders, AdminOrderSerializer, "Orders retrieved successfully.")


class AdminOrderDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, order_id):
        order = AdminOrderService().get_order(order_id)
        return item_response(request, "order", order, AdminOrderSerializer, "Order retrieved successfully.")
