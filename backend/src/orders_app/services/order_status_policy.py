from dataclasses import dataclass

from src.orders_app.models import OrderPaymentStatus, OrderStatus

FULFILMENT_FLOW = (
    OrderStatus.PENDING,
    OrderStatus.CONFIRMED,
    OrderStatus.PROCESSING,
    OrderStatus.SHIPPED,
    OrderStatus.DELIVERED,
)

ACTIVE_ORDER_STATUSES = frozenset({
    OrderStatus.PENDING,
    OrderStatus.CONFIRMED,
    OrderStatus.PROCESSING,
    OrderStatus.SHIPPED,
})
PAYABLE_ORDER_STATUSES = frozenset({OrderStatus.PENDING, OrderStatus.CONFIRMED})


@dataclass(frozen=True)
class ItemTransition:
    action: str
    source_statuses: frozenset
    target_status: str
    done_label: str

    def is_allowed_from(self, current_status):
        return current_status in self.source_statuses


CONFIRM = ItemTransition("confirm", frozenset({OrderStatus.PENDING}), OrderStatus.CONFIRMED, "confirmed")
PROCESS = ItemTransition("process", frozenset({OrderStatus.CONFIRMED}), OrderStatus.PROCESSING, "processed")
SHIP = ItemTransition("ship", frozenset({OrderStatus.PROCESSING}), OrderStatus.SHIPPED, "shipped")
DELIVER = ItemTransition("deliver", frozenset({OrderStatus.SHIPPED}), OrderStatus.DELIVERED, "delivered")

CANCELLABLE_ITEM_STATUSES = frozenset({OrderStatus.PENDING, OrderStatus.CONFIRMED, OrderStatus.PROCESSING})
CANCEL = ItemTransition("cancel", CANCELLABLE_ITEM_STATUSES, OrderStatus.CANCELLED, "cancelled")

SELLER_TRANSITIONS = {transition.action: transition for transition in (CONFIRM, PROCESS, SHIP, DELIVER)}


def is_payable(order):
    return order.payment_status == OrderPaymentStatus.UNPAID and order.status in PAYABLE_ORDER_STATUSES


def derive_order_status(item_statuses):
    active_statuses = [status for status in item_statuses if status != OrderStatus.CANCELLED]
    if not active_statuses:
        return OrderStatus.CANCELLED
    return min(active_statuses, key=FULFILMENT_FLOW.index)
