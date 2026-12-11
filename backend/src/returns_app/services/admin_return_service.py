from django.db import transaction

from src.inventory_app.services.order_stock_service import ITEM_RETURNED_REASON, OrderStockService
from src.payments_app.exceptions import PaymentGatewayError
from src.payments_app.services.refund_service import RefundService
from src.returns_app.exceptions import InvalidReturnTransition, ReturnNotFound, ReturnNotRefundable
from src.returns_app.repositories.return_repository import ReturnRepository
from src.returns_app.services.return_policy import COMPLETE, can_send_refund
from src.returns_app.services.return_workflow_service import ReturnWorkflowService


class AdminReturnService:

    def __init__(self, return_repository=ReturnRepository, workflow=None, stock_service=None, refund_service=None):
        self._return_repository = return_repository
        self._workflow = workflow or ReturnWorkflowService()
        self._stock_service = stock_service or OrderStockService()
        self._refund_service = refund_service or RefundService()

    def list_returns(self, filters):
        return self._return_repository.list_all(filters)

    def get_return(self, return_id):
        return_request = self._return_repository.get_by_id(return_id)
        if return_request is None:
            raise ReturnNotFound()
        return return_request

    def decide(self, admin, return_id, transition, note):
        self._workflow.apply(self.get_return(return_id), transition, admin, note)
        return self.get_return(return_id)

    def complete(self, admin, return_id, restock, note=""):
        return_request = self.get_return(return_id)
        self._refund_service.ensure_available()
        with transaction.atomic():
            self._workflow.apply(return_request, COMPLETE, admin, note, is_restocked=restock)
            if restock:
                self._stock_service.restore_for_order(
                    return_request.order_item.stock_reference,
                    admin,
                    reason=ITEM_RETURNED_REASON,
                )
        try:
            self._refund_service.refund_return(admin, return_request)
        except PaymentGatewayError:
            return self.get_return(return_id)
        return self.get_return(return_id)

    def send_refund(self, admin, return_id):
        return_request = self.get_return(return_id)
        if not can_send_refund(return_request.status, return_request.refund_status):
            raise InvalidReturnTransition("refunded")
        if self._refund_service.refund_return(admin, return_request) is None:
            raise ReturnNotRefundable()
        return self.get_return(return_id)
