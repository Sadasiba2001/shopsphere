from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Q, Sum

from src.payments_app.models import Refund, RefundStatus

ZERO = Decimal("0")


@dataclass(frozen=True)
class RefundTotals:
    reserved: Decimal
    processed: Decimal
    has_pending: bool


class RefundRepository:

    @staticmethod
    def create(**fields):
        return Refund.objects.create(**fields)

    @staticmethod
    def lock(refund_id):
        return Refund.objects.select_for_update().get(pk=refund_id)

    @staticmethod
    def find_for_gateway_refund(razorpay_refund_id, reference):
        condition = Q(razorpay_refund_id=razorpay_refund_id)
        if reference:
            condition |= Q(reference=reference)
        return Refund.objects.filter(condition).first()

    @staticmethod
    def get_with_payment(refund_id):
        return Refund.objects.select_related("payment__order", "payment__customer", "requested_by").filter(pk=refund_id).first()

    @staticmethod
    def reserved_total_for_trigger(payment_id, trigger):
        refunds = Refund.objects.filter(payment_id=payment_id, trigger=trigger).exclude(status=RefundStatus.FAILED)
        return refunds.aggregate(total=Sum("amount"))["total"] or ZERO

    @staticmethod
    def has_active_refund_for(source_reference):
        return Refund.objects.filter(source_reference=source_reference).exclude(status=RefundStatus.FAILED).exists()

    @staticmethod
    def count_pending(order_ids):
        return Refund.objects.filter(payment__order_id__in=order_ids, status=RefundStatus.PENDING).count()

    @staticmethod
    def payment_ids_with_pending(order_ids):
        refunds = Refund.objects.filter(payment__order_id__in=order_ids, status=RefundStatus.PENDING)
        return set(refunds.values_list("payment_id", flat=True))

    @staticmethod
    def totals_for_payment(payment_id):
        totals = Refund.objects.filter(payment_id=payment_id).aggregate(
            reserved=Sum("amount", filter=~Q(status=RefundStatus.FAILED)),
            processed=Sum("amount", filter=Q(status=RefundStatus.PROCESSED)),
            pending=Sum("amount", filter=Q(status=RefundStatus.PENDING)),
        )
        return RefundTotals(
            reserved=totals["reserved"] or ZERO,
            processed=totals["processed"] or ZERO,
            has_pending=bool(totals["pending"]),
        )

    @staticmethod
    def update(refund, changes):
        for field_name, value in changes.items():
            setattr(refund, field_name, value)
        refund.save(update_fields=[*changes, "updated_at"])
        return refund
