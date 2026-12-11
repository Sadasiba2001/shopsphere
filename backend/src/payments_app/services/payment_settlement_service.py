import logging

from django.db import transaction
from django.utils import timezone

from src.orders_app.models import OrderPaymentStatus
from src.orders_app.repositories.order_repository import OrderRepository
from src.payments_app.exceptions import PaymentDetailsMismatch
from src.payments_app.models import CAPTURED_PAYMENT_STATUSES, PaymentStatus, TransactionStatus, TransactionType
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.transaction_repository import PaymentTransactionRepository
from src.payments_app.services.order_refund_service import OrderRefundService
from src.payments_app.services.payment_notification_service import PaymentNotificationService
from src.payments_app.services.payment_policy import (
    DUPLICATE_CAPTURE_REASON,
    failure_reason_from,
    safe_payment_metadata,
    to_paise,
)

logger = logging.getLogger(__name__)

GATEWAY_CAPTURED = "captured"
GATEWAY_AUTHORIZED = "authorized"
GATEWAY_FAILED = "failed"
GATEWAY_REFUNDED = "refunded"


class PaymentSettlementService:

    def __init__(
        self,
        payment_repository=PaymentRepository,
        transaction_repository=PaymentTransactionRepository,
        order_repository=OrderRepository,
        refund_service=None,
        notifications=None,
    ):
        self._payment_repository = payment_repository
        self._transaction_repository = transaction_repository
        self._order_repository = order_repository
        self._refund_service = refund_service or OrderRefundService()
        self._notifications = notifications or PaymentNotificationService()

    def apply_gateway_payment(self, payment, entity, source):
        handlers = {
            GATEWAY_CAPTURED: self._capture,
            GATEWAY_AUTHORIZED: self._authorize,
            GATEWAY_FAILED: self._fail,
        }
        return self._apply(payment, entity, source, handlers.get(entity.get("status")))

    def apply_refunded_payment(self, payment, entity, source):
        return self._apply(payment, entity, source, self._capture)

    def _apply(self, payment, entity, source, handler):
        self._ensure_matches(payment, entity)
        with transaction.atomic():
            order = self._order_repository.lock(payment.order_id)
            payment = self._payment_repository.lock(payment.id)
            if handler is not None:
                handler(order, payment, entity, source)
        return payment

    @staticmethod
    def _ensure_matches(payment, entity):
        matches = (
            entity.get("order_id") == payment.razorpay_order_id
            and entity.get("amount") == to_paise(payment.amount)
            and entity.get("currency") == payment.currency
        )
        if not matches:
            logger.warning("Gateway payment details did not match payment %s", payment.reference)
            raise PaymentDetailsMismatch()

    def _capture(self, order, payment, entity, source):
        if payment.status in CAPTURED_PAYMENT_STATUSES:
            return
        if self._payment_repository.captured_exists_for_order(order.id, exclude_payment_id=payment.id):
            self._flag_duplicate_capture(payment, entity, source)
            return
        self._payment_repository.update(payment, {
            "status": PaymentStatus.SUCCESS,
            "razorpay_payment_id": entity["id"],
            "method": entity.get("method") or "",
            "failure_reason": "",
            "paid_at": timezone.now(),
        })
        self._record(payment, TransactionType.PAYMENT_SUCCESS, TransactionStatus.SUCCESS, source, entity)
        self._order_repository.update_order(order, {"payment_status": OrderPaymentStatus.PAID})
        self._notifications.payment_received(payment)
        if payment.amount > order.total_amount:
            self._refund_service.schedule_cancellation_refund(order.id)

    def _flag_duplicate_capture(self, payment, entity, source):
        if payment.is_duplicate and payment.razorpay_payment_id == entity["id"]:
            return
        logger.warning("Payment %s was captured for an order that is already paid", payment.reference)
        self._payment_repository.update(payment, {
            "status": PaymentStatus.PROCESSING,
            "razorpay_payment_id": entity["id"],
            "method": entity.get("method") or "",
            "failure_reason": DUPLICATE_CAPTURE_REASON,
            "is_duplicate": True,
        })
        self._record(payment, TransactionType.PAYMENT_SUCCESS, TransactionStatus.FAILED, source, entity)
        self._notifications.duplicate_payment(payment)

    def _authorize(self, order, payment, entity, source):
        if payment.status not in (PaymentStatus.PENDING, PaymentStatus.FAILED):
            return
        self._payment_repository.update(payment, {
            "status": PaymentStatus.PROCESSING,
            "razorpay_payment_id": entity["id"],
            "method": entity.get("method") or "",
            "failure_reason": "",
        })

    def _fail(self, order, payment, entity, source):
        if payment.status in CAPTURED_PAYMENT_STATUSES:
            return
        if payment.status == PaymentStatus.FAILED and payment.razorpay_payment_id == entity["id"]:
            return
        if payment.status == PaymentStatus.PROCESSING and payment.razorpay_payment_id not in (None, entity["id"]):
            return
        already_reported = payment.status == PaymentStatus.FAILED
        self._payment_repository.update(payment, {
            "status": PaymentStatus.FAILED,
            "razorpay_payment_id": entity["id"],
            "method": entity.get("method") or "",
            "failure_reason": failure_reason_from(entity),
        })
        self._record(payment, TransactionType.PAYMENT_FAILURE, TransactionStatus.FAILED, source, entity)
        if not already_reported:
            self._notifications.payment_failed(payment)

    def _record(self, payment, transaction_type, status, source, entity):
        self._transaction_repository.record(
            payment,
            transaction_type,
            status,
            source,
            payment.amount,
            gateway_reference=entity["id"],
            metadata=safe_payment_metadata(entity),
        )
