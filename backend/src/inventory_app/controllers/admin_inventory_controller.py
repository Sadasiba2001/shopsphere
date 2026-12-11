from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_query
from src.common.responses import success_response
from src.inventory_app.controllers.seller_inventory_controller import (
    INVENTORY_RETRIEVED_MESSAGE,
    validated_body,
)
from src.inventory_app.serializers.inventory_serializer import (
    AdminInventoryListQuerySerializer,
    AdminInventorySerializer,
    AdminMovementListQuerySerializer,
    AdminStockMovementSerializer,
    MovementListQuerySerializer,
    StockAdjustmentSerializer,
)
from src.inventory_app.services.inventory_service import InventoryService
from src.users_app.permissions import IsAdmin

MOVEMENTS_RETRIEVED_MESSAGE = "Stock movements retrieved successfully."


class AdminInventoryListController(APIView):
    permission_classes = [IsAdmin]
    low_stock_only = False

    def get(self, request):
        filters = {**validated_query(AdminInventoryListQuerySerializer, request), "low_stock": self.low_stock_only}
        inventories = InventoryService().list_inventory(filters)
        return paginated_response(request, self, inventories, AdminInventorySerializer, INVENTORY_RETRIEVED_MESSAGE)


class AdminLowStockController(AdminInventoryListController):
    low_stock_only = True


class AdminInventoryDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, product_id, variant_id=None):
        inventory = InventoryService().get_inventory(product_id, variant_id)
        return item_response(request, "inventory", inventory, AdminInventorySerializer, INVENTORY_RETRIEVED_MESSAGE)


class AdminStockAdjustController(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, product_id, variant_id=None):
        data = validated_body(StockAdjustmentSerializer, request)
        inventory, movement = InventoryService().admin_adjust(request.user, product_id, variant_id=variant_id, **data)
        return success_response(
            "Stock adjusted.",
            {
                "inventory": AdminInventorySerializer(inventory).data,
                "movement": AdminStockMovementSerializer(movement).data,
            },
        )


class AdminMovementListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminMovementListQuerySerializer, request)
        movements = InventoryService().list_movements(filters)
        return paginated_response(request, self, movements, AdminStockMovementSerializer, MOVEMENTS_RETRIEVED_MESSAGE)


class AdminProductMovementListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, product_id, variant_id=None):
        filters = validated_query(MovementListQuerySerializer, request)
        movements = InventoryService().list_product_movements(product_id, filters, variant_id)
        return paginated_response(request, self, movements, AdminStockMovementSerializer, MOVEMENTS_RETRIEVED_MESSAGE)
