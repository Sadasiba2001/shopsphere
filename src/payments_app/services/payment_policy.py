import secrets
from decimal import Decimal

from django.utils import timezone

from src.orders_app.models import OrderPaymentStatus
from src.payments_app.models import REASON_LENGTH, PaymentStatus, RefundStatus

PAISE_PER_RUPEE = 100
ZERO = Decimal("0.00")
MINIMUM_PAYABLE_AMOUNT = Decimal("1.00")
REFUNDABLE_PAYMENT_STATUSES = frozenset({
    PaymentStatus.SUCCESS,
    PaymentStatus.REFUND_PENDING,
    PaymentStatus.PARTIALLY_REFUNDED,
})
DUPLICATE_CAPTURE_REASON = "Captured after the order was already paid. Refund this payment from the Razorpay Dashboard."
DUPLICATE_REFUNDED_REASON = "Captured after the order was already paid, and refunded in full."
OPEN_PAYMENT_STATUSES = frozenset({PaymentStatus.PENDING, PaymentStatus.PROCESSING})

SAFE_PAYMENT_FIELDS = (
    "id",
    "status",
    "method",
    "amount",
    "currency",
    "order_id",
    "captured",
    "error_code",
    "error_description",
    "error_source",
    "error_step",
    "error_reason",
)
SAFE_REFUND_FIELDS = ("id", "payment_id", "amount", "currency", "status", "speed_processed")


def to_paise(amount):
    return int((Decimal(amount) * PAISE_PER_RUPEE).to_integral_exact())


def from_paise(amount):
    return Decimal(amount) / PAISE_PER_RUPEE


def generate_reference(prefix):
    return f"{prefix}-{timezone.now():%Y%m%d}-{secrets.token_hex(5).upper()}"


def safe_payment_metadata(entity):
    return {field: entity[field] for field in SAFE_PAYMENT_FIELDS if entity.get(field) is not None}


def safe_refund_metadata(entity):
    return {field: entity[field] for field in SAFE_REFUND_FIELDS if entity.get(field) is not None}


def failure_reason_from(entity, default="Payment failed."):
    reason = entity.get("error_description") or entity.get("error_reason") or default
    return str(reason)[:REASON_LENGTH]



def refundable_amount(payment):
    if payment.status not in REFUNDABLE_PAYMENT_STATUSES:
        return ZERO
    reserved = sum((refund.amount for refund in payment.refunds.all() if refund.status != RefundStatus.FAILED), ZERO)
    return payment.amount - reserved


def payment_status_after_refunds(amount, processed_total, has_pending):
    if processed_total >= amount:
        return PaymentStatus.REFUNDED
    if has_pending:
        return PaymentStatus.REFUND_PENDING
    if processed_total > 0:
        return PaymentStatus.PARTIALLY_REFUNDED
    return PaymentStatus.SUCCESS


def order_payment_status_after_refunds(amount, processed_total):
    if processed_total >= amount:
        return OrderPaymentStatus.REFUNDED
    if processed_total > 0:
        return OrderPaymentStatus.PARTIALLY_REFUNDED
    return OrderPaymentStatus.PAID
