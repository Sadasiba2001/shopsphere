from src.payments_app.services.refund_service import RefundService
from src.returns_app.repositories.return_repository import ReturnRepository
from src.returns_app.services.return_policy import OPEN_STATUSES


class ReturnObligationService:

    def __init__(self, return_repository=ReturnRepository, refund_service=None):
        self._return_repository = return_repository
        self._refund_service = refund_service or RefundService()

    def count_unresolved(self, **owner):
        open_returns = self._return_repository.count_with_status(OPEN_STATUSES, **owner)
        return open_returns + len(self.order_ids_awaiting_refund(**owner))

    def order_ids_awaiting_refund(self, **owner):
        unrefunded = self._return_repository.list_completed_without_refund(**owner)
        return [
            return_request.order_item.order_id for return_request in unrefunded if self._is_refund_due(return_request)
        ]

    def _is_refund_due(self, return_request):
        refundable = self._refund_service.refundable_amount_for_order(return_request.order_item.order_id)
        return refundable is not None and refundable > 0
