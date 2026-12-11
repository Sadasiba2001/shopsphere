from src.payments_app.services.payment_obligation_service import PaymentObligationService
from src.payments_app.services.payment_sync_service import PaymentSyncService
from src.returns_app.services.return_obligation_service import ReturnObligationService

MAX_PAYMENTS_PER_CHECK = 20


class PaymentVerification:

    def __init__(self, payment_obligations=None, return_obligations=None, sync_service=None):
        self._payment_obligations = payment_obligations or PaymentObligationService()
        self._return_obligations = return_obligations or ReturnObligationService()
        self._sync_service = sync_service or PaymentSyncService()

    def verify(self, owners):
        payment_ids = set()
        for owner in owners:
            awaiting_refund = self._return_obligations.order_ids_awaiting_refund(**owner)
            payment_ids |= self._payment_obligations.payment_ids_to_verify(**owner)
            payment_ids |= self._payment_obligations.captured_payment_ids(awaiting_refund)
        self._sync_service.verify_payments(sorted(payment_ids)[:MAX_PAYMENTS_PER_CHECK])
