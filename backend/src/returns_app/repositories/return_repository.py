from django.db.models import OuterRef, Prefetch, Q, Subquery

from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.payments_app.models import Refund, RefundStatus
from src.returns_app.models import ReturnRequest, ReturnStatus, ReturnStatusHistory

ORDERINGS = {
    **DATE_ORDERINGS,
    "amount": ("refund_amount", "id"),
    "-amount": ("-refund_amount", "-id"),
}


class ReturnRepository:

    @staticmethod
    def create(**fields):
        return ReturnRequest.objects.create(**fields)

    @staticmethod
    def lock(return_id):
        return ReturnRequest.objects.select_for_update().get(pk=return_id)

    @staticmethod
    def update(return_request, changes):
        for field_name, value in changes.items():
            setattr(return_request, field_name, value)
        return_request.save(update_fields=[*changes, "updated_at"])
        return return_request

    @staticmethod
    def record_history(return_request, new_status, changed_by, previous_status="", note=""):
        return ReturnStatusHistory.objects.create(
            return_request=return_request,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            note=note,
        )

    @classmethod
    def get_by_id(cls, return_id):
        return cls._detailed().filter(pk=return_id).first()

    @classmethod
    def list_for_customer(cls, customer_id, status=None):
        return cls._filter_status(cls._detailed().filter(customer_id=customer_id), status)

    @classmethod
    def get_for_customer(cls, return_id, customer_id):
        return cls._detailed().filter(pk=return_id, customer_id=customer_id).first()

    @classmethod
    def list_for_shop(cls, shop_id, status=None, ordering=None):
        returns = cls._filter_status(cls._detailed().filter(order_item__shop_id=shop_id), status)
        return apply_ordering(returns, ORDERINGS, ordering)

    @classmethod
    def get_for_shop(cls, return_id, shop_id):
        return cls._detailed().filter(pk=return_id, order_item__shop_id=shop_id).first()

    @classmethod
    def list_for_order(cls, order_id):
        returns = cls._detailed().filter(order_item__order_id=order_id)
        return returns.exclude(status=ReturnStatus.CANCELLED)

    @classmethod
    def list_all(cls, filters):
        returns = cls._filter_status(cls._detailed(), filters.get("status"))
        if filters.get("shop") is not None:
            returns = returns.filter(order_item__shop_id=filters["shop"])
        if filters.get("search"):
            search = filters["search"]
            returns = returns.filter(reference__icontains=search) | returns.filter(
                order_item__order__order_number__icontains=search
            )
        return apply_ordering(returns, ORDERINGS, filters.get("ordering"))

    @classmethod
    def count_with_status(cls, statuses, customer_id=None, shop_id=None):
        return cls._owned(ReturnRequest.objects.filter(status__in=statuses), customer_id, shop_id).count()

    @classmethod
    def list_completed_without_refund(cls, customer_id=None, shop_id=None):
        missing_refund = Q(refund_status__isnull=True) | Q(refund_status=RefundStatus.FAILED)
        completed = cls._detailed().filter(missing_refund, status=ReturnStatus.COMPLETED)
        return list(cls._owned(completed, customer_id, shop_id))

    @staticmethod
    def _owned(returns, customer_id, shop_id):
        if customer_id is not None:
            returns = returns.filter(customer_id=customer_id)
        if shop_id is not None:
            returns = returns.filter(order_item__shop_id=shop_id)
        return returns

    @staticmethod
    def _filter_status(returns, status):
        return returns.filter(status=status) if status else returns

    @staticmethod
    def _detailed():
        latest_refund = Refund.objects.filter(source_reference=OuterRef("reference")).order_by("-id")
        return ReturnRequest.objects.select_related(
            "customer",
            "order_item__order",
            "order_item__shop__owner",
        ).prefetch_related(
            Prefetch("status_history", queryset=ReturnStatusHistory.objects.select_related("changed_by"), to_attr="history"),
        ).annotate(
            refund_status=Subquery(latest_refund.values("status")[:1]),
            refunded_amount=Subquery(latest_refund.values("amount")[:1]),
            refund_payment_id=Subquery(latest_refund.values("payment_id")[:1]),
        )
