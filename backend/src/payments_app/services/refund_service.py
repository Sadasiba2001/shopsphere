import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from src.orders_app.repositories.order_repository import OrderRepository
from src.payments_app.exceptions import (
    InvalidRefundAmount,
    PaymentGatewayNotConfigured,
    PaymentGatewayRejected,
    PaymentNotFound,
    PaymentNotRefundable,
    RefundNotFound,
    RefundNotRetryable,
    RefundStillInProgress,
)
from src.payments_app.models import (
    CAPTURED_PAYMENT_STATUSES,
    REASON_LENGTH,
    PaymentStatus,
    RefundStatus,
    RefundTrigger,
    TransactionSource,
    TransactionStatus,
    TransactionType,
)
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.refund_repository import ZERO, RefundRepository
from src.payments_app.repositories.transaction_repository import PaymentTransactionRepository
from src.payments_app.services.payment_notification_service import PaymentNotificationService
from src.payments_app.services.payment_policy import (
    DUPLICATE_REFUNDED_REASON,
    REFUNDABLE_PAYMENT_STATUSES,
    from_paise,
    generate_reference,
    order_payment_status_after_refunds,
    payment_status_after_refunds,
    safe_refund_metadata,
    to_paise,
)
from src.payments_app.services.razorpay_gateway import RazorpayGateway

logger = logging.getLogger(__name__)

REFUND_REFERENCE_PREFIX = "RFD"
DASHBOARD_REFUND_REASON = "Refunded from the Razorpay Dashboard"
CANCELLATION_REFUND_REASON = "Refund for cancelled items"
GATEWAY_REFUND_STATUSES = {
    "pending": RefundStatus.PENDING,
    "processed": RefundStatus.PROCESSED,
    "failed": RefundStatus.FAILED,
}
UNCONFIRMED_REFUND_WINDOW = timedelta(minutes=5)
UNSENT_REFUND_FAILURE = "The payment gateway never received this refund."
DEFAULT_REFUND_FAILURE = "The payment gateway reported that the refund failed."


class RefundService:

    def __init__(
        self,
        gateway=None,
        payment_repository=PaymentRepository,
        refund_repository=RefundRepository,
        transaction_repository=PaymentTransactionRepository,
        order_repository=OrderRepository,
        notifications=None,
    ):
        self._gateway = gateway or RazorpayGateway()
        self._payment_repository = payment_repository
        self._refund_repository = refund_repository
        self._transaction_repository = transaction_repository
        self._order_repository = order_repository
        self._notifications = notifications or PaymentNotificationService()

    def create_refund(self, requested_by, payment_id, amount, reason, trigger=RefundTrigger.ADMIN):
        self._gateway.ensure_configured()
        return self._request(requested_by, payment_id, reason, trigger, self._fixed_amount(amount))

    def ensure_available(self):
        self._gateway.ensure_configured()

    def refundable_amount_for_order(self, order_id):
        payment = self._payment_repository.find_captured_for_order(order_id)
        return None if payment is None else self._refundable_amount(payment)

    def refund_return(self, requested_by, return_request):
        payment = self._payment_repository.find_captured_for_order(return_request.order_item.order_id)
        if payment is None:
            raise PaymentNotFound()
        return self._refund_returned_item(
            requested_by,
            payment.id,
            return_request.refund_amount,
            return_request.reference,
        )

    def refund_cancellation(self, payment_id, requested_by=None, limit=None):
        return self._request(
            requested_by,
            payment_id,
            CANCELLATION_REFUND_REASON,
            RefundTrigger.CANCELLATION,
            self._cancelled_amount(limit),
        )

    def _refund_returned_item(self, requested_by, payment_id, amount, return_reference):
        self._gateway.ensure_configured()
        return self._request(
            requested_by,
            payment_id,
            f"Refund for return {return_reference}",
            RefundTrigger.RETURN,
            self._returned_amount(amount, return_reference),
            return_reference,
        )

    def _request(self, requested_by, payment_id, reason, trigger, amount_for, source_reference=""):
        source = self._source_for(trigger)
        with transaction.atomic():
            refund, payment = self._reserve(
                requested_by,
                payment_id,
                reason,
                trigger,
                source,
                amount_for,
                source_reference,
            )
        if refund is None:
            return None
        try:
            entity = self._gateway.create_refund(
                payment.razorpay_payment_id,
                to_paise(refund.amount),
                refund.reference,
                {"refund_reference": refund.reference, "reason": reason},
            )
        except (PaymentGatewayRejected, PaymentGatewayNotConfigured) as error:
            self._mark_failed(refund, error.message, source)
            raise
        self.apply_gateway_refund(refund, entity, source)
        return self._refund_repository.get_with_payment(refund.id)

    def retry_refund(self, admin, refund_id):
        refund = self._require_refund(refund_id)
        if refund.status != RefundStatus.FAILED:
            raise RefundNotRetryable()
        if refund.trigger == RefundTrigger.RETURN:
            retried = self._refund_returned_item(admin, refund.payment_id, refund.amount, refund.source_reference)
            if retried is None:
                raise RefundNotRetryable("This return has already been refunded.")
            return retried
        if refund.trigger != RefundTrigger.CANCELLATION:
            return self.create_refund(admin, refund.payment_id, refund.amount, refund.reason, refund.trigger)
        self._gateway.ensure_configured()
        retried = self.refund_cancellation(refund.payment_id, admin, limit=refund.amount)
        if retried is None:
            raise RefundNotRetryable("The cancelled items have already been refunded.")
        return retried

    def sync_refund(self, refund_id):
        refund = self._require_refund(refund_id)
        if refund.status != RefundStatus.PENDING:
            return refund
        entity = self._find_gateway_refund(refund)
        if entity is not None:
            self.apply_gateway_refund(refund, entity, TransactionSource.ADMIN)
        elif refund.created_at > timezone.now() - UNCONFIRMED_REFUND_WINDOW:
            raise RefundStillInProgress()
        else:
            self._mark_failed(refund, UNSENT_REFUND_FAILURE, TransactionSource.ADMIN)
        return self._refund_repository.get_with_payment(refund.id)

    def record_gateway_refund(self, payment, entity, source):
        with transaction.atomic():
            self._order_repository.lock(payment.order_id)
            payment = self._payment_repository.lock(payment.id)
            refund = self._refund_repository.find_for_gateway_refund(entity["id"], self._reference_from(entity))
            if not self._is_recordable(payment, refund, entity):
                logger.warning("Gateway refund %s was not recorded for payment %s", entity["id"], payment.reference)
                return None
            if refund is None:
                refund = self._refund_repository.create(
                    reference=generate_reference(REFUND_REFERENCE_PREFIX),
                    payment=payment,
                    amount=from_paise(entity["amount"]),
                    reason=DASHBOARD_REFUND_REASON,
                )
            return self.apply_gateway_refund(refund, entity, source)

    @staticmethod
    def _reference_from(entity):
        notes = entity.get("notes")
        return entity.get("receipt") or (notes.get("refund_reference") if isinstance(notes, dict) else None)

    @staticmethod
    def _is_recordable(payment, refund, entity):
        is_captured = payment.is_duplicate or payment.status in CAPTURED_PAYMENT_STATUSES
        belongs_to_payment = (
            entity.get("payment_id") == payment.razorpay_payment_id and entity.get("currency") == payment.currency
        )
        if not is_captured or not belongs_to_payment:
            return False
        if refund is None:
            return GATEWAY_REFUND_STATUSES.get(entity.get("status")) not in (None, RefundStatus.FAILED)
        return refund.payment_id == payment.id and entity.get("amount") == to_paise(refund.amount)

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
            self._notifications.refund_updated(refund, source)
        return refund

    @staticmethod
    def _source_for(trigger):
        return TransactionSource.ADMIN if trigger == RefundTrigger.ADMIN else TransactionSource.SYSTEM

    def _require_refund(self, refund_id):
        refund = self._refund_repository.get_with_payment(refund_id)
        if refund is None:
            raise RefundNotFound()
        return refund

    def _find_gateway_refund(self, refund):
        entities = self._gateway.list_refunds(refund.payment.razorpay_payment_id)
        for entity in entities:
            same_refund = entity["id"] == refund.razorpay_refund_id or entity.get("receipt") == refund.reference
            if same_refund and entity.get("amount") == to_paise(refund.amount):
                return entity
        return None

    @staticmethod
    def _fixed_amount(amount):
        def amount_for(order, payment, refundable):
            refund_amount = refundable if amount is None else amount
            if payment.status not in REFUNDABLE_PAYMENT_STATUSES:
                raise PaymentNotRefundable()
            if refundable <= 0 or refund_amount > refundable:
                raise InvalidRefundAmount(f"Refund amount exceeds the refundable amount of {refundable}.")
            return refund_amount

        return amount_for

    def _cancelled_amount(self, limit):
        def amount_for(order, payment, refundable):
            already_refunded = self._refund_repository.reserved_total_for_trigger(payment.id, RefundTrigger.CANCELLATION)
            due = payment.amount - order.total_amount - already_refunded
            return min(due, refundable) if limit is None else min(due, refundable, limit)

        return amount_for

    def _returned_amount(self, amount, return_reference):
        def amount_for(order, payment, refundable):
            if self._refund_repository.has_active_refund_for(return_reference):
                return ZERO
            return min(amount, refundable)

        return amount_for

    def _refundable_amount(self, payment):
        return payment.amount - self._refund_repository.totals_for_payment(payment.id).reserved

    def _reserve(self, requested_by, payment_id, reason, trigger, source, amount_for, source_reference):
        payment = self._payment_repository.get_by_id(payment_id)
        if payment is None:
            raise PaymentNotFound()
        order = self._order_repository.lock(payment.order_id)
        payment = self._payment_repository.lock(payment.id)
        refundable = self._refundable_amount(payment)
        amount = amount_for(order, payment, refundable)
        if amount <= 0:
            return None, payment
        refund = self._refund_repository.create(
            reference=generate_reference(REFUND_REFERENCE_PREFIX),
            payment=payment,
            amount=amount,
            trigger=trigger,
            source_reference=source_reference,
            reason=reason,
            requested_by=requested_by,
            status=RefundStatus.PENDING,
        )
        self._transaction_repository.record(
            payment,
            TransactionType.REFUND_INITIATED,
            TransactionStatus.PENDING,
            source,
            refund.amount,
            gateway_reference=refund.reference,
            refund=refund,
        )
        self._sync_statuses(order, payment)
        return refund, payment

    def _mark_failed(self, refund, failure_reason, source):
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
                source,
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
        if payment.is_duplicate:
            self._close_refunded_duplicate(payment, totals)
            return
        payment_status = payment_status_after_refunds(payment.amount, totals.processed, totals.has_pending)
        if payment.status != payment_status:
            self._payment_repository.update(payment, {"status": payment_status})
        order_status = order_payment_status_after_refunds(payment.amount, totals.processed)
        if order.payment_status != order_status:
            self._order_repository.update_order(order, {"payment_status": order_status})

    def _close_refunded_duplicate(self, payment, totals):
        if totals.processed < payment.amount or payment.status == PaymentStatus.REFUNDED:
            return
        self._payment_repository.update(payment, {
            "status": PaymentStatus.REFUNDED,
            "failure_reason": DUPLICATE_REFUNDED_REASON,
        })
