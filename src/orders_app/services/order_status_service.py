from django.db import transaction

from src.cart_app.services.cart_pricing import ZERO, money
from src.inventory_app.services.order_stock_service import OrderStockService
from src.orders_app.exceptions import InvalidOrderTransition
from src.orders_app.models import OrderStatus
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.repositories.order_status_history_repository import OrderStatusHistoryRepository
from src.orders_app.services.order_status_policy import derive_order_status


class OrderStatusService:

    def __init__(self, order_repository=OrderRepository, history_repository=OrderStatusHistoryRepository, stock_service=None):
        self._order_repository = order_repository
        self._history_repository = history_repository
        self._stock_service = stock_service or OrderStockService()

    def apply(self, order_id, transition, changed_by, reason="", shop_id=None):
        with transaction.atomic():
            order = self._order_repository.lock(order_id)
            eligible_items = [
                item
                for item in self._order_repository.list_items(order.id, shop_id)
                if transition.is_allowed_from(item.status)
            ]
            moved_items = [item for item in eligible_items if self._move(item, transition)]
            if not moved_items:
                raise InvalidOrderTransition(transition.done_label)
            for item in moved_items:
                self._history_repository.record(
                    order,
                    transition.target_status,
                    changed_by,
                    previous_status=item.status,
                    order_item=item,
                    reason=reason,
                )
                if transition.target_status == OrderStatus.CANCELLED:
                    self._stock_service.restore_for_order(item.stock_reference, changed_by)
            self._sync_order(order, changed_by, reason)

    def _move(self, item, transition):
        return self._order_repository.update_item_status_if(item.id, transition.source_statuses, transition.target_status)

    def _sync_order(self, order, changed_by, reason):
        items = self._order_repository.list_items(order.id)
        active_items = [item for item in items if item.status != OrderStatus.CANCELLED]
        subtotal = money(sum((item.unit_price * item.quantity for item in active_items), ZERO))
        discount_amount = money(sum((item.discount_amount for item in active_items), ZERO))
        previous_status = order.status
        new_status = derive_order_status([item.status for item in items])
        self._order_repository.update_order(order, {
            "status": new_status,
            "subtotal": subtotal,
            "discount_amount": discount_amount,
            "total_amount": money(subtotal - discount_amount + order.delivery_charge),
        })
        if new_status != previous_status:
            self._history_repository.record(order, new_status, changed_by, previous_status=previous_status, reason=reason)
