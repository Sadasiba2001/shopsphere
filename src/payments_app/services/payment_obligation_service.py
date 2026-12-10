from src.orders_app.models import OrderStatus
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.services.order_status_policy import ACTIVE_ORDER_STATUSES
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.refund_repository import RefundRepository
from src.payments_app.services.payment_policy import REFUNDABLE_PAYMENT_STATUSES, ZERO

FULFILLABLE_ITEM_STATUSES = ACTIVE_ORDER_STATUSES | {OrderStatus.DELIVERED}


class PaymentObligationService:

    def __init__(
        self,
        payment_repository=PaymentRepository,
        refund_repository=RefundRepository,
        order_repository=OrderRepository,
    ):
        self._payment_repository = payment_repository
        self._refund_repository = refund_repository
        self._order_repository = order_repository

    def count_unsettled_payments(self, **owner):
        item_statuses = OrderStatus.values if "customer_id" in owner else FULFILLABLE_ITEM_STATUSES
        order_ids = self._order_repository.order_ids_with_items(item_statuses, **owner)
        return self._payment_repository.count_unsettled(order_ids, ACTIVE_ORDER_STATUSES)

    def count_outstanding_refunds(self, **owner):
        order_ids = self._order_repository.order_ids_with_items(OrderStatus.values, **owner)
        return self._refund_repository.count_pending(order_ids) + self._count_unpaid_cancellation_refunds(owner)

    def _count_unpaid_cancellation_refunds(self, owner):
        order_ids = self._order_repository.order_ids_with_items((OrderStatus.CANCELLED,), **owner)
        payments = self._payment_repository.list_paid_above_order_total(order_ids, REFUNDABLE_PAYMENT_STATUSES)
        return sum(1 for payment in payments if self._is_cancellation_refund_due(payment))

    @staticmethod
    def _is_cancellation_refund_due(payment):
        cancelled_amount = payment.amount - payment.order.total_amount
        owed_for_cancellation = cancelled_amount - (payment.cancellation_refunded_total or ZERO)
        refundable = payment.amount - (payment.refunded_total or ZERO)
        return min(owed_for_cancellation, refundable) > 0
