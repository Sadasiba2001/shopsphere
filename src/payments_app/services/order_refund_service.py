import logging

from django.db import transaction

from src.common.exceptions import DomainError
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.services.payment_notification_service import PaymentNotificationService
from src.payments_app.services.refund_service import RefundService

logger = logging.getLogger(__name__)


class OrderRefundService:

    def __init__(self, payment_repository=PaymentRepository, refund_service_factory=RefundService, notifications=None):
        self._payment_repository = payment_repository
        self._refund_service_factory = refund_service_factory
        self._notifications = notifications or PaymentNotificationService()

    def schedule_cancellation_refund(self, order_id, requested_by=None):
        transaction.on_commit(lambda: self.refund_cancelled_amount(order_id, requested_by), robust=True)

    def refund_cancelled_amount(self, order_id, requested_by=None):
        payment = self._payment_repository.find_captured_for_order(order_id)
        if payment is None:
            return None
        try:
            return self._refund_service_factory().refund_cancellation(payment.id, requested_by)
        except DomainError as error:
            logger.warning("Cancellation refund for payment %s needs attention: %s", payment.reference, type(error).__name__)
            self._notifications.refund_needs_attention(payment)
            return None
