from src.payments_app.models import CAPTURED_PAYMENT_STATUSES, TransactionSource
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.services.payment_query_service import PaymentQueryService
from src.payments_app.services.payment_settlement_service import (
    GATEWAY_AUTHORIZED,
    GATEWAY_CAPTURED,
    GATEWAY_FAILED,
    PaymentSettlementService,
)
from src.payments_app.services.razorpay_gateway import RazorpayGateway

ATTEMPT_PRIORITY = (GATEWAY_CAPTURED, GATEWAY_AUTHORIZED, GATEWAY_FAILED)


class PaymentSyncService:

    def __init__(
        self,
        gateway=None,
        payment_repository=PaymentRepository,
        settlement_service=None,
        query_service=None,
    ):
        self._gateway = gateway or RazorpayGateway()
        self._payment_repository = payment_repository
        self._settlement_service = settlement_service or PaymentSettlementService()
        self._query_service = query_service or PaymentQueryService()

    def sync_my_payment(self, customer, payment_id):
        payment = self._query_service.get_my_payment(customer, payment_id)
        self._sync(payment, TransactionSource.CUSTOMER)
        return self._query_service.get_my_payment(customer, payment_id)

    def sync_payment(self, payment_id):
        payment = self._query_service.get_payment(payment_id)
        self._sync(payment, TransactionSource.ADMIN)
        return self._query_service.get_payment(payment_id)

    def _sync(self, payment, source):
        if payment.status in CAPTURED_PAYMENT_STATUSES:
            return
        attempt = self._relevant_attempt(self._gateway.list_order_payments(payment.razorpay_order_id))
        if attempt is not None:
            self._settlement_service.apply_gateway_payment(payment, attempt, source)

    @staticmethod
    def _relevant_attempt(attempts):
        for status in ATTEMPT_PRIORITY:
            matching = [attempt for attempt in attempts if attempt.get("status") == status]
            if matching:
                return max(matching, key=lambda attempt: attempt.get("created_at") or 0)
        return None
