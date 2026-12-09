from src.payments_app.exceptions import PaymentNotFound
from src.payments_app.repositories.payment_repository import PaymentRepository


def require_payment(payment):
    if payment is None:
        raise PaymentNotFound()
    return payment


class PaymentQueryService:

    def __init__(self, payment_repository=PaymentRepository):
        self._payment_repository = payment_repository

    def list_my_payments(self, customer, status=None):
        return self._payment_repository.list_for_customer(customer.id, status)

    def get_my_payment(self, customer, payment_id):
        return require_payment(self._payment_repository.get_for_customer(payment_id, customer.id))

    def list_payments(self, filters):
        return self._payment_repository.list_all(filters)

    def get_payment(self, payment_id):
        return require_payment(self._payment_repository.get_by_id(payment_id))
