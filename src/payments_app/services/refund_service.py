from django.db import transaction

from src.orders_app.repositories.order_repository import OrderRepository
from src.payments_app.exceptions import InvalidRefundAmount, PaymentGatewayRejected, PaymentNotFound, PaymentNotRefundable
from src.payments_app.models import (
    REASON_LENGTH,
    RefundStatus,
    TransactionSource,
    TransactionStatus,
    TransactionType,
)
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.refund_repository import RefundRepository
from src.payments_app.repositories.transaction_repository import PaymentTransactionRepository
from src.payments_app.services.payment_policy import (
    REFUNDABLE_PAYMENT_STATUSES,
    generate_reference,
    order_payment_status_after_refunds,
    payment_status_after_refunds,
    safe_refund_metadata,
    to_paise,
)
from src.payments_app.services.razorpay_gateway import RazorpayGateway

REFUND_REFERENCE_PREFIX = "RFD"
GATEWAY_REFUND_STATUSES = {
    "pending": RefundStatus.PENDING,
    "processed": RefundStatus.PROCESSED,
    "failed": RefundStatus.FAILED,
}
DEFAULT_REFUND_FAILURE = "The payment gateway reported that the refund failed."


class RefundService:

    def __init__(
        self,
        gateway=None,
        payment_repository=PaymentRepository,
        refund_repository=RefundRepository,
        transaction_repository=PaymentTransactionRepository,
        order_repository=OrderRepository,
    ):
        self._gateway = gateway or RazorpayGateway()
        self._payment_repository = payment_repository
        self._refund_repository = refund_repository
        self._transaction_repository = transaction_repository
        self._order_repository = order_repository

    def create_refund(self, admin, payment_id, amount, reason):
        self._gateway.ensure_configured()
        refund, payment = self._reserve(admin, payment_id, amount, reason)
        try:
            entity = self._gateway.create_refund(
                payment.razorpay_payment_id,
                to_paise(refund.amount),
                refund.reference,
                {"refund_reference": refund.reference, "reason": reason},
            )
        except PaymentGatewayRejected as error:
            self._mark_failed(refund, error.message)
            raise
        self.apply_gateway_refund(refund, entity, TransactionSource.ADMIN)
        return self._refund_repository.get_with_payment(refund.id)

    def apply_gateway_refund(self, refund, entity, source):
        target_status = GATEWAY_REFUND_STATUSES.get(entity.get("status"), RefundStatus.PENDING)
        with transaction.atomic():
            order, payment, refund = self._lock(refund)
            if refund.status == RefundStatus.PROCESSED:
                return refund
            if refund.status == target_status and refund.razorpay_refund_id == entity["id"]:
                return refund
            changes = {"razorpay_refund_id": entity["id"], "status": target_status}
            if target_status == RefundStatus.FAILED:
                changes["failure_reason"] = DEFAULT_REFUND_FAILURE
            self._refund_repository.update(refund, changes)
            self._record_outcome(payment, refund, source, entity)
            self._sync_statuses(order, payment)
        return refund

    def _reserve(self, admin, payment_id, amount, reason):
        with transaction.atomic():
            payment = self._payment_repository.get_by_id(payment_id)
            if payment is None:
                raise PaymentNotFound()
            order = self._order_repository.lock(payment.order_id)
            payment = self._payment_repository.lock(payment.id)
            if payment.status not in REFUNDABLE_PAYMENT_STATUSES:
                raise PaymentNotRefundable()
            refundable = payment.amount - self._refund_repository.totals_for_payment(payment.id).reserved
            refund_amount = refundable if amount is None else amount
            if refundable <= 0 or refund_amount > refundable:
                raise InvalidRefundAmount(f"Refund amount exceeds the refundable amount of {refundable}.")
            refund = self._refund_repository.create(
                reference=generate_reference(REFUND_REFERENCE_PREFIX),
                payment=payment,
                amount=refund_amount,
                reason=reason,
                requested_by=admin,
                status=RefundStatus.PENDING,
            )
            self._transaction_repository.record(
                payment,
                TransactionType.REFUND_INITIATED,
                TransactionStatus.PENDING,
                TransactionSource.ADMIN,
                refund.amount,
                gateway_reference=refund.reference,
                refund=refund,
            )
            self._sync_statuses(order, payment)
        return refund, payment

    def _mark_failed(self, refund, failure_reason):
        with transaction.atomic():
            order, payment, refund = self._lock(refund)
            if refund.status != RefundStatus.PENDING or refund.razorpay_refund_id:
                return
            self._refund_repository.update(refund, {
                "status": RefundStatus.FAILED,
                "failure_reason": failure_reason[:REASON_LENGTH],
            })
            self._transaction_repository.record(
                payment,
                TransactionType.REFUND_FAILURE,
                TransactionStatus.FAILED,
                TransactionSource.ADMIN,
                refund.amount,
                gateway_reference=refund.reference,
                refund=refund,
            )
            self._sync_statuses(order, payment)

    def _lock(self, refund):
        order = self._order_repository.lock(refund.payment.order_id)
        payment = self._payment_repository.lock(refund.payment_id)
        return order, payment, self._refund_repository.lock(refund.id)

    def _record_outcome(self, payment, refund, source, entity):
        outcomes = {
            RefundStatus.PROCESSED: (TransactionType.REFUND_SUCCESS, TransactionStatus.SUCCESS),
            RefundStatus.FAILED: (TransactionType.REFUND_FAILURE, TransactionStatus.FAILED),
        }
        outcome = outcomes.get(refund.status)
        if outcome is None:
            return
        self._transaction_repository.record(
            payment,
            *outcome,
            source,
            refund.amount,
            gateway_reference=entity["id"],
            metadata=safe_refund_metadata(entity),
            refund=refund,
        )

    def _sync_statuses(self, order, payment):
        totals = self._refund_repository.totals_for_payment(payment.id)
        payment_status = payment_status_after_refunds(payment.amount, totals.processed, totals.has_pending)
        if payment.status != payment_status:
            self._payment_repository.update(payment, {"status": payment_status})
        order_status = order_payment_status_after_refunds(payment.amount, totals.processed)
        if order.payment_status != order_status:
            self._order_repository.update_order(order, {"payment_status": order_status})
