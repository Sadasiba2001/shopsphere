from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_query
from src.common.responses import success_response
from src.inventory_app.serializers.inventory_serializer import (
    InventoryListQuerySerializer,
    InventorySerializer,
    LowStockThresholdSerializer,
    MovementListQuerySerializer,
    StockAdjustmentSerializer,
    StockInSerializer,
    StockMovementSerializer,
    StockOutSerializer,
)
from src.inventory_app.services.inventory_service import InventoryService
from src.users_app.permissions import IsSeller

INVENTORY_RETRIEVED_MESSAGE = "Inventory retrieved successfully."


def stock_change_response(message, inventory, movement):
    return success_response(
        message,
        {
            "inventory": InventorySerializer(inventory).data,
            "movement": StockMovementSerializer(movement).data,
        },
    )


def validated_body(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class SellerInventoryListController(APIView):
    permission_classes = [IsSeller]
    low_stock_only = False

    def get(self, request):
        filters = {**validated_query(InventoryListQuerySerializer, request), "low_stock": self.low_stock_only}
        inventories = InventoryService().list_my_inventory(request.user, filters)
        return paginated_response(request, self, inventories, InventorySerializer, INVENTORY_RETRIEVED_MESSAGE)


class SellerLowStockController(SellerInventoryListController):
    low_stock_only = True


class SellerInventoryDetailController(APIView):
    permission_classes = [IsSeller]

    def get(self, request, product_id, variant_id=None):
        inventory = InventoryService().get_my_inventory(request.user, product_id, variant_id)
        return item_response(request, "inventory", inventory, InventorySerializer, INVENTORY_RETRIEVED_MESSAGE)

    def patch(self, request, product_id, variant_id=None):
        data = validated_body(LowStockThresholdSerializer, request)
        inventory = InventoryService().update_low_stock_threshold(
            request.user,
            product_id,
            data["low_stock_threshold"],
            variant_id,
        )
        return item_response(request, "inventory", inventory, InventorySerializer, "Low-stock threshold updated.")


class SellerStockInController(APIView):
    permission_classes = [IsSeller]

    def post(self, request, product_id, variant_id=None):
        data = validated_body(StockInSerializer, request)
        inventory, movement = InventoryService().stock_in(request.user, product_id, variant_id=variant_id, **data)
        return stock_change_response("Stock added.", inventory, movement)


class SellerStockOutController(APIView):
    permission_classes = [IsSeller]

    def post(self, request, product_id, variant_id=None):
        data = validated_body(StockOutSerializer, request)
        inventory, movement = InventoryService().stock_out(request.user, product_id, variant_id=variant_id, **data)
        return stock_change_response("Stock removed.", inventory, movement)


class SellerStockAdjustController(APIView):
    permission_classes = [IsSeller]

    def post(self, request, product_id, variant_id=None):
        data = validated_body(StockAdjustmentSerializer, request)
        inventory, movement = InventoryService().adjust(request.user, product_id, variant_id=variant_id, **data)
        return stock_change_response("Stock adjusted.", inventory, movement)


class SellerMovementListController(APIView):
    permission_classes = [IsSeller]

    def get(self, request, product_id, variant_id=None):
        filters = validated_query(MovementListQuerySerializer, request)
        movements = InventoryService().list_my_movements(request.user, product_id, filters, variant_id)
        return paginated_response(
            request,
            self,
            movements,
            StockMovementSerializer,
            "Stock movements retrieved successfully.",
        )
