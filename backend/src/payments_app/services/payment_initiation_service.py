from dataclasses import dataclass

from django.db import transaction

from src.orders_app.exceptions import OrderNotFound
from src.orders_app.models import Order, OrderPaymentStatus
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.services.order_status_policy import PAYABLE_ORDER_STATUSES
from src.payments_app.exceptions import OrderAlreadyPaid, OrderNotPayable, PaymentGatewayRejected
from src.payments_app.models import DEFAULT_CURRENCY, PaymentStatus, TransactionSource, TransactionStatus, TransactionType
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.transaction_repository import PaymentTransactionRepository
from src.payments_app.services.payment_policy import (
    MINIMUM_PAYABLE_AMOUNT,
    OPEN_PAYMENT_STATUSES,
    generate_reference,
    to_paise,
)
from src.payments_app.services.razorpay_gateway import RazorpayGateway

PAYMENT_REFERENCE_PREFIX = "PAY"


@dataclass(frozen=True)
class PaymentCheckout:
    payment: object
    key_id: str
    created: bool


class PaymentInitiationService:

    def __init__(
        self,
        gateway=None,
        payment_repository=PaymentRepository,
        transaction_repository=PaymentTransactionRepository,
        order_repository=OrderRepository,
    ):
        self._gateway = gateway or RazorpayGateway()
        self._payment_repository = payment_repository
        self._transaction_repository = transaction_repository
        self._order_repository = order_repository

    def initiate(self, customer, order_id):
        key_id = self._gateway.key_id
        with transaction.atomic():
            order = self._lock_customer_order(customer, order_id)
            self._ensure_payable(order)
            open_payment = self._payment_repository.find_open_for_order(order.id, OPEN_PAYMENT_STATUSES)
            if open_payment is not None and open_payment.status == PaymentStatus.PROCESSING:
                raise OrderNotPayable("A payment for this order is already being processed.")
            if open_payment is not None and open_payment.amount == order.total_amount:
                return PaymentCheckout(open_payment, key_id, created=False)
            payment = self._create_payment(customer, order)
        return PaymentCheckout(payment, key_id, created=True)

    def _lock_customer_order(self, customer, order_id):
        try:
            order = self._order_repository.lock(order_id)
        except Order.DoesNotExist as error:
            raise OrderNotFound() from error
        if order.customer_id != customer.id:
            raise OrderNotFound()
        return order

    def _ensure_payable(self, order):
        if order.payment_status != OrderPaymentStatus.UNPAID or self._payment_repository.captured_exists_for_order(order.id):
            raise OrderAlreadyPaid()
        if order.status not in PAYABLE_ORDER_STATUSES:
            raise OrderNotPayable("Only pending or confirmed orders can be paid.")
        if order.total_amount < MINIMUM_PAYABLE_AMOUNT:
            raise OrderNotPayable("The order total is below the minimum payable amount.")

    def _create_payment(self, customer, order):
        reference = generate_reference(PAYMENT_REFERENCE_PREFIX)
        amount_paise = to_paise(order.total_amount)
        gateway_order = self._gateway.create_order(
            amount_paise,
            DEFAULT_CURRENCY,
            reference,
            {"order_number": order.order_number, "payment_reference": reference},
        )
        if gateway_order.get("amount") != amount_paise or gateway_order.get("currency") != DEFAULT_CURRENCY:
            raise PaymentGatewayRejected("The payment gateway returned an order with unexpected details.")
        payment = self._payment_repository.create(
            reference=reference,
            order=order,
            customer=customer,
            razorpay_order_id=gateway_order["id"],
            amount=order.total_amount,
            currency=DEFAULT_CURRENCY,
            status=PaymentStatus.PENDING,
        )
        self._transaction_repository.record(
            payment,
            TransactionType.PAYMENT_INITIATED,
            TransactionStatus.PENDING,
            TransactionSource.CUSTOMER,
            payment.amount,
            gateway_reference=gateway_order["id"],
            metadata={"razorpay_order_status": gateway_order.get("status", "")},
        )
        return payment
