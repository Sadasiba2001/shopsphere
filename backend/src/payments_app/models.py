from django.conf import settings
from django.db import models
from django.db.models import Q

from src.orders_app.models import MONEY_OPTIONS, Order

GATEWAY_ID_LENGTH = 64
REFERENCE_LENGTH = 32
REASON_LENGTH = 255
DEFAULT_CURRENCY = "INR"


class PaymentStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PROCESSING = "PROCESSING", "Processing"
    SUCCESS = "SUCCESS", "Success"
    FAILED = "FAILED", "Failed"
    REFUND_PENDING = "REFUND_PENDING", "Refund pending"
    PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "Partially refunded"
    REFUNDED = "REFUNDED", "Refunded"


CAPTURED_PAYMENT_STATUSES = (
    PaymentStatus.SUCCESS,
    PaymentStatus.REFUND_PENDING,
    PaymentStatus.PARTIALLY_REFUNDED,
    PaymentStatus.REFUNDED,
)


class PaymentGateway(models.TextChoices):
    RAZORPAY = "RAZORPAY", "Razorpay"


class Payment(models.Model):

    Status = PaymentStatus

    reference = models.CharField(max_length=REFERENCE_LENGTH, unique=True, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payments")
    gateway = models.CharField(max_length=20, choices=PaymentGateway.choices, default=PaymentGateway.RAZORPAY)
    razorpay_order_id = models.CharField(max_length=GATEWAY_ID_LENGTH, unique=True)
    razorpay_payment_id = models.CharField(max_length=GATEWAY_ID_LENGTH, unique=True, null=True, blank=True)
    amount = models.DecimalField(**MONEY_OPTIONS)
    currency = models.CharField(max_length=3, default=DEFAULT_CURRENCY)
    method = models.CharField(max_length=32, blank=True)
    status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    failure_reason = models.CharField(max_length=REASON_LENGTH, blank=True)
    is_duplicate = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=PaymentStatus.values), name="payment_status_valid"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="payment_amount_positive"),
            models.UniqueConstraint(
                fields=["order"],
                condition=Q(status__in=CAPTURED_PAYMENT_STATUSES, is_duplicate=False),
                name="payment_one_captured_per_order",
            ),
        ]
        indexes = [
            models.Index(fields=["customer", "-created_at"], name="payment_customer_created_idx"),
            models.Index(fields=["status", "-created_at"], name="payment_status_created_idx"),
            models.Index(fields=["order", "status"], name="payment_order_status_idx"),
        ]

    def __str__(self):
        return self.reference


class RefundStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PROCESSED = "PROCESSED", "Processed"
    FAILED = "FAILED", "Failed"


class RefundTrigger(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    CANCELLATION = "CANCELLATION", "Order cancellation"
    RETURN = "RETURN", "Return request"


class Refund(models.Model):

    Status = RefundStatus
    Trigger = RefundTrigger

    reference = models.CharField(max_length=REFERENCE_LENGTH, unique=True, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(**MONEY_OPTIONS)
    razorpay_refund_id = models.CharField(max_length=GATEWAY_ID_LENGTH, unique=True, null=True, blank=True)
    status = models.CharField(max_length=10, choices=RefundStatus.choices, default=RefundStatus.PENDING)
    trigger = models.CharField(max_length=12, choices=RefundTrigger.choices, default=RefundTrigger.ADMIN)
    source_reference = models.CharField(max_length=REFERENCE_LENGTH, blank=True, db_index=True)
    reason = models.CharField(max_length=REASON_LENGTH)
    failure_reason = models.CharField(max_length=REASON_LENGTH, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_refunds",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=RefundStatus.values), name="refund_status_valid"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="refund_amount_positive"),
            models.CheckConstraint(condition=Q(trigger__in=RefundTrigger.values), name="refund_trigger_valid"),
        ]
        indexes = [
            models.Index(fields=["payment", "status"], name="refund_payment_status_idx"),
        ]

    def __str__(self):
        return self.reference


class TransactionType(models.TextChoices):
    PAYMENT_INITIATED = "PAYMENT_INITIATED", "Payment initiated"
    PAYMENT_SUCCESS = "PAYMENT_SUCCESS", "Payment success"
    PAYMENT_FAILURE = "PAYMENT_FAILURE", "Payment failure"
    REFUND_INITIATED = "REFUND_INITIATED", "Refund initiated"
    REFUND_SUCCESS = "REFUND_SUCCESS", "Refund success"
    REFUND_FAILURE = "REFUND_FAILURE", "Refund failure"


class TransactionStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SUCCESS = "SUCCESS", "Success"
    FAILED = "FAILED", "Failed"


class TransactionSource(models.TextChoices):
    CUSTOMER = "CUSTOMER", "Customer"
    ADMIN = "ADMIN", "Admin"
    WEBHOOK = "WEBHOOK", "Webhook"
    SYSTEM = "SYSTEM", "System"


class PaymentTransaction(models.Model):

    Type = TransactionType
    Status = TransactionStatus
    Source = TransactionSource

    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="transactions")
    refund = models.ForeignKey(Refund, on_delete=models.PROTECT, null=True, blank=True, related_name="transactions")
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)
    status = models.CharField(max_length=10, choices=TransactionStatus.choices)
    source = models.CharField(max_length=10, choices=TransactionSource.choices)
    amount = models.DecimalField(**MONEY_OPTIONS)
    gateway_reference = models.CharField(max_length=GATEWAY_ID_LENGTH, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(transaction_type__in=TransactionType.values),
                name="payment_transaction_type_valid",
            ),
            models.CheckConstraint(
                condition=Q(status__in=TransactionStatus.values),
                name="payment_transaction_status_valid",
            ),
            models.CheckConstraint(condition=Q(amount__gte=0), name="payment_transaction_amount_valid"),
        ]
        indexes = [
            models.Index(fields=["payment", "created_at"], name="payment_txn_payment_idx"),
        ]

    def __str__(self):
        return f"{self.transaction_type} for payment {self.payment_id}"


class WebhookEventStatus(models.TextChoices):
    PROCESSED = "PROCESSED", "Processed"
    IGNORED = "IGNORED", "Ignored"
    REJECTED = "REJECTED", "Rejected"


class WebhookEvent(models.Model):

    Status = WebhookEventStatus

    event_id = models.CharField(max_length=GATEWAY_ID_LENGTH, unique=True)
    event_type = models.CharField(max_length=64)
    status = models.CharField(max_length=10, choices=WebhookEventStatus.choices, default=WebhookEventStatus.PROCESSED)
    payment = models.ForeignKey(
        Payment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="webhook_events",
    )
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=WebhookEventStatus.values), name="webhook_event_status_valid"),
        ]

    def __str__(self):
        return f"{self.event_type} {self.event_id}"
