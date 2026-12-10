from django.db.models import OuterRef, Prefetch, Subquery

from src.payments_app.models import Refund
from src.returns_app.models import ReturnRequest, ReturnStatus, ReturnStatusHistory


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
    def list_for_shop(cls, shop_id, status=None):
        return cls._filter_status(cls._detailed().filter(order_item__shop_id=shop_id), status)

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
