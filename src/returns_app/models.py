from django.conf import settings
from django.db import models
from django.db.models import Q

from src.orders_app.models import MONEY_OPTIONS, OrderItem
from src.payments_app.models import REFERENCE_LENGTH

NOTE_LENGTH = 500


class ReturnStatus(models.TextChoices):
    REQUESTED = "REQUESTED", "Requested"
    SELLER_ACCEPTED = "SELLER_ACCEPTED", "Accepted by the seller"
    SELLER_REJECTED = "SELLER_REJECTED", "Disputed by the seller"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"


class ReturnReason(models.TextChoices):
    DAMAGED = "DAMAGED", "Damaged or faulty"
    WRONG_ITEM = "WRONG_ITEM", "Wrong item received"
    NOT_AS_DESCRIBED = "NOT_AS_DESCRIBED", "Not as described"
    NO_LONGER_NEEDED = "NO_LONGER_NEEDED", "No longer needed"
    OTHER = "OTHER", "Other"


class ReturnRequest(models.Model):

    Status = ReturnStatus
    Reason = ReturnReason

    reference = models.CharField(max_length=REFERENCE_LENGTH, unique=True, editable=False)
    order_item = models.ForeignKey(OrderItem, on_delete=models.PROTECT, related_name="return_requests")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="return_requests")
    reason = models.CharField(max_length=20, choices=ReturnReason.choices)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=ReturnStatus.choices, default=ReturnStatus.REQUESTED)
    refund_amount = models.DecimalField(**MONEY_OPTIONS)
    is_restocked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=ReturnStatus.values), name="return_status_valid"),
            models.CheckConstraint(condition=Q(reason__in=ReturnReason.values), name="return_reason_valid"),
            models.CheckConstraint(condition=Q(refund_amount__gt=0), name="return_refund_amount_positive"),
            models.CheckConstraint(
                condition=Q(is_restocked=False) | Q(status=ReturnStatus.COMPLETED),
                name="return_restocked_only_when_completed",
            ),
            models.UniqueConstraint(
                fields=["order_item"],
                condition=~Q(status=ReturnStatus.CANCELLED),
                name="return_unique_per_order_item",
            ),
        ]
        indexes = [
            models.Index(fields=["customer", "-created_at"], name="return_customer_created_idx"),
            models.Index(fields=["status", "-created_at"], name="return_status_created_idx"),
        ]

    def __str__(self):
        return self.reference


class ReturnStatusHistory(models.Model):
    return_request = models.ForeignKey(ReturnRequest, on_delete=models.CASCADE, related_name="status_history")
    previous_status = models.CharField(max_length=16, choices=ReturnStatus.choices, blank=True)
    new_status = models.CharField(max_length=16, choices=ReturnStatus.choices)
    note = models.CharField(max_length=NOTE_LENGTH, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="return_status_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "return status history"
        constraints = [
            models.CheckConstraint(condition=Q(new_status__in=ReturnStatus.values), name="return_history_status_valid"),
        ]

    def __str__(self):
        return f"{self.previous_status or 'NEW'} -> {self.new_status} on return {self.return_request_id}"
