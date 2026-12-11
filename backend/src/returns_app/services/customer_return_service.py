from dataclasses import dataclass

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from src.orders_app.exceptions import OrderItemNotFound, OrderNotFound
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.repositories.order_status_history_repository import OrderStatusHistoryRepository
from src.payments_app.services.payment_policy import generate_reference
from src.payments_app.services.refund_service import RefundService
from src.returns_app.exceptions import ReturnNotAllowed, ReturnNotFound
from src.returns_app.models import ReturnRequest, ReturnStatus
from src.returns_app.repositories.return_repository import ReturnRepository
from src.returns_app.services.return_notification_service import ReturnNotificationService
from src.returns_app.services.return_policy import CANCEL, blocked_reason, paid_for_item
from src.returns_app.services.return_workflow_service import ReturnWorkflowService

RETURN_REFERENCE_PREFIX = "RET"


@dataclass(frozen=True)
class ItemReturnState:
    order_item_id: int
    return_request: ReturnRequest | None
    blocked_reason: str | None


class CustomerReturnService:

    def __init__(
        self,
        return_repository=ReturnRepository,
        order_repository=OrderRepository,
        history_repository=OrderStatusHistoryRepository,
        refund_service=None,
        workflow=None,
        notifications=None,
    ):
        self._return_repository = return_repository
        self._order_repository = order_repository
        self._history_repository = history_repository
        self._refund_service = refund_service or RefundService()
        self._workflow = workflow or ReturnWorkflowService()
        self._notifications = notifications or ReturnNotificationService()

    def list_my_returns(self, customer, status=None):
        return self._return_repository.list_for_customer(customer.id, status)

    def get_my_return(self, customer, return_id):
        return_request = self._return_repository.get_for_customer(return_id, customer.id)
        if return_request is None:
            raise ReturnNotFound()
        return return_request

    def list_item_states(self, customer, order_id):
        order = self._order_repository.get_for_customer(order_id, customer.id)
        if order is None:
            raise OrderNotFound()
        return self._item_states(order.id, order.visible_items)

    def request_return(self, customer, order_item_id, reason, details=""):
        item = self._order_repository.find_item_for_customer(order_item_id, customer.id)
        if item is None:
            raise OrderItemNotFound()
        with transaction.atomic():
            self._order_repository.lock(item.order_id)
            item = self._order_repository.find_item_for_customer(order_item_id, customer.id)
            state = self._item_states(item.order_id, [item])[0]
            if state.blocked_reason:
                raise ReturnNotAllowed(state.blocked_reason)
            return_request = self._return_repository.create(
                reference=generate_reference(RETURN_REFERENCE_PREFIX),
                order_item=item,
                customer=customer,
                reason=reason,
                details=details,
                refund_amount=paid_for_item(item),
            )
            self._return_repository.record_history(return_request, ReturnStatus.REQUESTED, customer)
            self._notifications.status_changed(return_request.id, ReturnStatus.REQUESTED)
        return self.get_my_return(customer, return_request.id)

    def cancel_return(self, customer, return_id):
        self._workflow.apply(self.get_my_return(customer, return_id), CANCEL, customer)
        return self.get_my_return(customer, return_id)

    def _item_states(self, order_id, items):
        returns = {request.order_item_id: request for request in self._return_repository.list_for_order(order_id)}
        delivered_dates = self._history_repository.delivered_dates(order_id)
        refundable = self._refund_service.refundable_amount_for_order(order_id)
        now = timezone.now()
        return [
            ItemReturnState(
                order_item_id=item.id,
                return_request=returns.get(item.id),
                blocked_reason=blocked_reason(
                    item,
                    item.id in returns,
                    refundable,
                    delivered_dates.get(item.id),
                    settings.RETURN_WINDOW_DAYS,
                    now,
                ),
            )
            for item in items
        ]
