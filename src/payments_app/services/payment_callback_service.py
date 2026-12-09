from src.payments_app.exceptions import InvalidPaymentSignature, OrderAlreadyPaid, PaymentNotFound
from src.payments_app.models import CAPTURED_PAYMENT_STATUSES, TransactionSource
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.services.payment_settlement_service import PaymentSettlementService
from src.payments_app.services.razorpay_gateway import RazorpayGateway


class PaymentCallbackService:

    def __init__(self, gateway=None, payment_repository=PaymentRepository, settlement_service=None):
        self._gateway = gateway or RazorpayGateway()
        self._payment_repository = payment_repository
        self._settlement_service = settlement_service or PaymentSettlementService()

    def verify(self, customer, razorpay_order_id, razorpay_payment_id, signature):
        payment = self._require_payment(customer, razorpay_order_id)
        if not self._gateway.is_valid_payment_signature(razorpay_order_id, razorpay_payment_id, signature):
            raise InvalidPaymentSignature()
        if payment.status in CAPTURED_PAYMENT_STATUSES:
            if payment.razorpay_payment_id != razorpay_payment_id:
                raise OrderAlreadyPaid()
            return self._reload(customer, payment)
        return self._sync_from_gateway(customer, payment, razorpay_payment_id)

    def report_failure(self, customer, razorpay_order_id, razorpay_payment_id):
        payment = self._require_payment(customer, razorpay_order_id)
        return self._sync_from_gateway(customer, payment, razorpay_payment_id)

    def _sync_from_gateway(self, customer, payment, razorpay_payment_id):
        entity = self._gateway.fetch_payment(razorpay_payment_id)
        self._settlement_service.apply_gateway_payment(payment, entity, TransactionSource.CUSTOMER)
        return self._reload(customer, payment)

    def _require_payment(self, customer, razorpay_order_id):
        payment = self._payment_repository.find_by_razorpay_order_id(razorpay_order_id, customer.id)
        if payment is None:
            raise PaymentNotFound()
        return payment

    def _reload(self, customer, payment):
        return self._payment_repository.get_for_customer(payment.id, customer.id)
