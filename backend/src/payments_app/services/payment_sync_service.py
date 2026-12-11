import logging

from django.db import transaction

from src.payments_app.exceptions import (
    PaymentDetailsMismatch,
    PaymentGatewayNotConfigured,
    PaymentGatewayRejected,
    PaymentGatewayUnreachable,
)
from src.payments_app.models import CAPTURED_PAYMENT_STATUSES, TransactionSource
from src.payments_app.services.payment_query_service import PaymentQueryService
from src.payments_app.services.payment_settlement_service import (
    GATEWAY_AUTHORIZED,
    GATEWAY_CAPTURED,
    GATEWAY_FAILED,
    GATEWAY_REFUNDED,
    PaymentSettlementService,
)
from src.payments_app.services.razorpay_gateway import RazorpayGateway
from src.payments_app.services.refund_service import RefundService

logger = logging.getLogger(__name__)

ATTEMPT_PRIORITY = (GATEWAY_CAPTURED, GATEWAY_REFUNDED, GATEWAY_AUTHORIZED, GATEWAY_FAILED)


class PaymentSyncService:

    def __init__(
        self,
        gateway=None,
        settlement_service=None,
        query_service=None,
        refund_service=None,
    ):
        self._gateway = gateway or RazorpayGateway()
        self._settlement_service = settlement_service or PaymentSettlementService()
        self._query_service = query_service or PaymentQueryService()
        self._refund_service = refund_service or RefundService(gateway=self._gateway)

    def sync_my_payment(self, customer, payment_id):
        payment = self._query_service.get_my_payment(customer, payment_id)
        if payment.status not in CAPTURED_PAYMENT_STATUSES:
            self._sync(payment, TransactionSource.CUSTOMER)
        return self._query_service.get_my_payment(customer, payment_id)

    def sync_payment(self, payment_id):
        payment = self._query_service.get_payment(payment_id)
        self._sync(payment, TransactionSource.ADMIN)
        return self._query_service.get_payment(payment_id)

    def verify_payments(self, payment_ids):
        for payment_id in payment_ids:
            try:
                self._sync(self._query_service.get_payment(payment_id), TransactionSource.SYSTEM)
            except (PaymentGatewayNotConfigured, PaymentGatewayUnreachable) as error:
                logger.warning("Payments could not be verified with the gateway: %s", type(error).__name__)
                return
            except (PaymentGatewayRejected, PaymentDetailsMismatch) as error:
                logger.warning("Payment %s could not be verified: %s", payment_id, type(error).__name__)

    def _sync(self, payment, source):
        attempt = self._find_attempt(payment)
        refunds = self._list_refunds(payment, attempt)
        with transaction.atomic():
            if attempt is not None:
                self._settle(payment, attempt, source)
            for refund in refunds:
                self._refund_service.record_gateway_refund(payment, refund, source)

    def _settle(self, payment, attempt, source):
        if attempt["status"] == GATEWAY_REFUNDED:
            self._settlement_service.apply_refunded_payment(payment, attempt, source)
        else:
            self._settlement_service.apply_gateway_payment(payment, attempt, source)

    def _list_refunds(self, payment, attempt):
        if payment.status in CAPTURED_PAYMENT_STATUSES:
            return self._gateway.list_refunds(payment.razorpay_payment_id)
        if attempt is not None and (payment.is_duplicate or attempt["status"] == GATEWAY_REFUNDED):
            return self._gateway.list_refunds(attempt["id"])
        return []

    def _find_attempt(self, payment):
        if payment.status in CAPTURED_PAYMENT_STATUSES:
            return None
        attempts = self._gateway.list_order_payments(payment.razorpay_order_id)
        for status in ATTEMPT_PRIORITY:
            matching = [attempt for attempt in attempts if attempt.get("status") == status]
            if matching:
                return max(matching, key=lambda attempt: attempt.get("created_at") or 0)
        return None
