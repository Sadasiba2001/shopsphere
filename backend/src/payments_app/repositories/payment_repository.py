from django.db.models import F, Prefetch, Q, Sum

from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.payments_app.models import (
    CAPTURED_PAYMENT_STATUSES,
    Payment,
    PaymentStatus,
    PaymentTransaction,
    Refund,
    RefundStatus,
    RefundTrigger,
)

RESERVED_REFUND_STATUSES = (RefundStatus.PENDING, RefundStatus.PROCESSED)
ORDERINGS = {
    **DATE_ORDERINGS,
    "amount": ("amount", "id"),
    "-amount": ("-amount", "-id"),
}


class PaymentRepository:

    @staticmethod
    def create(**fields):
        return Payment.objects.create(**fields)

    @staticmethod
    def lock(payment_id):
        return Payment.objects.select_for_update().get(pk=payment_id)

    @staticmethod
    def find_by_razorpay_order_id(razorpay_order_id, customer_id=None):
        payments = Payment.objects.filter(razorpay_order_id=razorpay_order_id)
        if customer_id is not None:
            payments = payments.filter(customer_id=customer_id)
        return payments.first()

    @staticmethod
    def find_by_razorpay_payment_id(razorpay_payment_id):
        if not razorpay_payment_id:
            return None
        return Payment.objects.filter(razorpay_payment_id=razorpay_payment_id).first()

    @staticmethod
    def find_open_for_order(order_id, open_statuses):
        return Payment.objects.filter(order_id=order_id, status__in=open_statuses).first()

    @classmethod
    def find_captured_for_order(cls, order_id):
        return cls._captured().filter(order_id=order_id).first()

    @classmethod
    def captured_ids_for_orders(cls, order_ids):
        return set(cls._captured().filter(order_id__in=order_ids).values_list("pk", flat=True))

    @classmethod
    def captured_exists_for_order(cls, order_id, exclude_payment_id=None):
        payments = cls._captured().filter(order_id=order_id)
        if exclude_payment_id is not None:
            payments = payments.exclude(pk=exclude_payment_id)
        return payments.exists()

    @staticmethod
    def unsettled_ids(order_ids, active_order_statuses):
        unsettled = Q(status=PaymentStatus.PROCESSING) | Q(
            status=PaymentStatus.PENDING,
            order__status__in=active_order_statuses,
        )
        return set(Payment.objects.filter(unsettled, order_id__in=order_ids).values_list("pk", flat=True))

    @staticmethod
    def list_paid_above_order_total(order_ids, refundable_statuses):
        reserved = Q(refunds__status__in=RESERVED_REFUND_STATUSES)
        return list(
            Payment.objects.filter(
                order_id__in=order_ids,
                status__in=refundable_statuses,
                amount__gt=F("order__total_amount"),
            )
            .select_related("order")
            .annotate(
                refunded_total=Sum("refunds__amount", filter=reserved),
                cancellation_refunded_total=Sum(
                    "refunds__amount",
                    filter=reserved & Q(refunds__trigger=RefundTrigger.CANCELLATION),
                ),
            )
        )

    @staticmethod
    def update(payment, changes):
        for field_name, value in changes.items():
            setattr(payment, field_name, value)
        payment.save(update_fields=[*changes, "updated_at"])
        return payment

    @classmethod
    def get_for_customer(cls, payment_id, customer_id):
        return cls._with_details(Payment.objects.filter(pk=payment_id, customer_id=customer_id)).first()

    @classmethod
    def list_for_customer(cls, customer_id, filters):
        payments = Payment.objects.filter(customer_id=customer_id)
        if filters.get("status"):
            payments = payments.filter(status=filters["status"])
        if filters.get("order") is not None:
            payments = payments.filter(order_id=filters["order"])
        return cls._with_details(payments)

    @classmethod
    def get_by_id(cls, payment_id):
        return cls._with_details(Payment.objects.filter(pk=payment_id)).first()

    @classmethod
    def list_all(cls, filters):
        payments = Payment.objects.all()
        if filters.get("status"):
            payments = payments.filter(status=filters["status"])
        if filters.get("order_number"):
            payments = payments.filter(order__order_number__iexact=filters["order_number"])
        if filters.get("date_from"):
            payments = payments.filter(created_at__date__gte=filters["date_from"])
        if filters.get("date_to"):
            payments = payments.filter(created_at__date__lte=filters["date_to"])
        if filters.get("search"):
            payments = payments.filter(cls._search_filter(filters["search"]))
        return cls._with_details(apply_ordering(payments, ORDERINGS, filters.get("ordering")))

    @staticmethod
    def _captured():
        return Payment.objects.filter(status__in=CAPTURED_PAYMENT_STATUSES, is_duplicate=False)

    @staticmethod
    def _search_filter(term):
        condition = (
            Q(reference__iexact=term)
            | Q(razorpay_order_id__iexact=term)
            | Q(razorpay_payment_id__iexact=term)
        )
        if term.isdigit():
            condition |= Q(pk=int(term))
        return condition

    @staticmethod
    def _with_details(payments):
        return payments.select_related("order", "customer").prefetch_related(
            Prefetch("refunds", queryset=Refund.objects.select_related("requested_by")),
            Prefetch("transactions", queryset=PaymentTransaction.objects.all()),
        )
