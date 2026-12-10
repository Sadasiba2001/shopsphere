from django.db import transaction

from src.cart_app.services.cart_pricing import ZERO, money
from src.coupons_app.services.coupon_service import CouponService
from src.inventory_app.services.order_stock_service import OrderStockService
from src.orders_app.exceptions import InvalidOrderTransition, ItemsNotEligible, OrderItemNotFound
from src.orders_app.models import OrderStatus
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.repositories.order_status_history_repository import OrderStatusHistoryRepository
from src.orders_app.services.order_notification_service import OrderNotificationService
from src.orders_app.services.order_status_policy import derive_order_status
from src.payments_app.services.order_refund_service import OrderRefundService


class OrderStatusService:

    def __init__(
        self,
        order_repository=OrderRepository,
        history_repository=OrderStatusHistoryRepository,
        stock_service=None,
        refund_service=None,
        notifications=None,
        coupon_service=None,
    ):
        self._order_repository = order_repository
        self._history_repository = history_repository
        self._stock_service = stock_service or OrderStockService()
        self._refund_service = refund_service or OrderRefundService()
        self._notifications = notifications or OrderNotificationService()
        self._coupon_service = coupon_service or CouponService()

    def apply(self, order_id, transition, changed_by, reason="", shop_id=None, item_ids=None):
        with transaction.atomic():
            order = self._order_repository.lock(order_id)
            eligible_items = self._eligible_items(order, transition, shop_id, item_ids)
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
            if transition.target_status == OrderStatus.CANCELLED:
                self._refund_service.schedule_cancellation_refund(order.id, changed_by)
            self._notifications.items_changed(
                order.id,
                [item.id for item in moved_items],
                transition.target_status,
                changed_by,
                reason,
            )

    def _eligible_items(self, order, transition, shop_id, item_ids):
        items = self._order_repository.list_items(order.id, shop_id)
        if item_ids is None:
            return [item for item in items if transition.is_allowed_from(item.status)]
        selected_items = [item for item in items if item.id in item_ids]
        if len(selected_items) != len(set(item_ids)):
            raise OrderItemNotFound()
        if not all(transition.is_allowed_from(item.status) for item in selected_items):
            raise ItemsNotEligible(transition.done_label)
        return selected_items

    def _move(self, item, transition):
        return self._order_repository.update_item_status_if(item.id, transition.source_statuses, transition.target_status)

    def _sync_order(self, order, changed_by, reason):
        items = self._order_repository.list_items(order.id)
        active_items = [item for item in items if item.status != OrderStatus.CANCELLED]
        subtotal = money(sum((item.unit_price * item.quantity for item in active_items), ZERO))
        discount_amount = money(sum((item.discount_amount for item in active_items), ZERO))
        coupon_discount = money(sum((item.coupon_discount for item in active_items), ZERO))
        delivery_charge = order.delivery_charge if active_items else ZERO
        previous_status = order.status
        new_status = derive_order_status([item.status for item in items])
        self._order_repository.update_order(order, {
            "status": new_status,
            "subtotal": subtotal,
            "discount_amount": discount_amount,
            "coupon_discount": coupon_discount,
            "delivery_charge": delivery_charge,
            "total_amount": money(subtotal - discount_amount - coupon_discount + delivery_charge),
        })
        if not active_items:
            self._coupon_service.release(order.id)
        if new_status != previous_status:
            self._history_repository.record(order, new_status, changed_by, previous_status=previous_status, reason=reason)
