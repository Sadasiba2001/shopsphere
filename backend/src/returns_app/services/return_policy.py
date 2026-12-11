from dataclasses import dataclass
from datetime import timedelta

from src.orders_app.models import OrderStatus
from src.payments_app.models import RefundStatus
from src.returns_app.models import ReturnStatus

UNDECIDED_STATUSES = (ReturnStatus.REQUESTED, ReturnStatus.SELLER_ACCEPTED, ReturnStatus.SELLER_REJECTED)
OPEN_STATUSES = (*UNDECIDED_STATUSES, ReturnStatus.APPROVED)
REFUND_ACTION = "refund"


@dataclass(frozen=True)
class ReturnTransition:
    action: str
    source_statuses: tuple
    target_status: str
    done_label: str


CANCEL = ReturnTransition("cancel", OPEN_STATUSES, ReturnStatus.CANCELLED, "cancelled")
SELLER_ACCEPT = ReturnTransition("accept", (ReturnStatus.REQUESTED,), ReturnStatus.SELLER_ACCEPTED, "accepted")
SELLER_REJECT = ReturnTransition("reject", (ReturnStatus.REQUESTED,), ReturnStatus.SELLER_REJECTED, "disputed")
APPROVE = ReturnTransition("approve", UNDECIDED_STATUSES, ReturnStatus.APPROVED, "approved")
REJECT = ReturnTransition("reject", OPEN_STATUSES, ReturnStatus.REJECTED, "rejected")
COMPLETE = ReturnTransition("complete", (ReturnStatus.APPROVED,), ReturnStatus.COMPLETED, "completed")

CUSTOMER_TRANSITIONS = (CANCEL,)
SELLER_TRANSITIONS = (SELLER_ACCEPT, SELLER_REJECT)
ADMIN_TRANSITIONS = (APPROVE, REJECT, COMPLETE)


def available_actions(status, transitions):
    return [transition.action for transition in transitions if status in transition.source_statuses]


def can_send_refund(status, refund_status):
    return status == ReturnStatus.COMPLETED and refund_status in (None, RefundStatus.FAILED)


def paid_for_item(item):
    return item.item_total - item.coupon_discount


def blocked_reason(item, has_return, refundable, delivered_at, window_days, now):
    if item.status != OrderStatus.DELIVERED:
        return "You can return an item after it has been delivered."
    if has_return:
        return "A return has already been requested for this item."
    if refundable is None:
        return "This order hasn't been paid, so there is nothing to refund."
    if refundable <= 0 or paid_for_item(item) <= 0:
        return "This item has already been refunded."
    if delivered_at is None or now > delivered_at + timedelta(days=window_days):
        return f"The {window_days}-day return period for this item has ended."
    return None
