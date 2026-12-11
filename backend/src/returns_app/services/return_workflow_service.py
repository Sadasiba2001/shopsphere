from django.db import transaction

from src.orders_app.repositories.order_repository import OrderRepository
from src.returns_app.exceptions import InvalidReturnTransition
from src.returns_app.repositories.return_repository import ReturnRepository
from src.returns_app.services.return_notification_service import ReturnNotificationService


class ReturnWorkflowService:

    def __init__(self, return_repository=ReturnRepository, order_repository=OrderRepository, notifications=None):
        self._return_repository = return_repository
        self._order_repository = order_repository
        self._notifications = notifications or ReturnNotificationService()

    def apply(self, return_request, transition, changed_by, note="", **changes):
        with transaction.atomic():
            self._order_repository.lock(return_request.order_item.order_id)
            locked = self._return_repository.lock(return_request.id)
            if locked.status not in transition.source_statuses:
                raise InvalidReturnTransition(transition.done_label)
            previous_status = locked.status
            self._return_repository.update(locked, {"status": transition.target_status, **changes})
            self._return_repository.record_history(
                locked,
                transition.target_status,
                changed_by,
                previous_status=previous_status,
                note=note,
            )
            self._notifications.status_changed(locked.id, transition.target_status, note)
