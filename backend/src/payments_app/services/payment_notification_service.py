from django.db import transaction

from src.notifications_app.services.payment_emails import PaymentEmails
from src.payments_app.models import RefundStatus, TransactionSource
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.refund_repository import RefundRepository
from src.users_app.repositories.user_repository import UserRepository

DUPLICATE_PAYMENT_ALERT = (
    "A customer paid twice for the same order. The order is already paid, so refund this payment in the Razorpay Dashboard."
)
REFUND_ALERT = "A refund to a customer didn't go through. Check the refund and retry it if needed."


class PaymentNotificationService:

    def __init__(
        self,
        payment_repository=PaymentRepository,
        refund_repository=RefundRepository,
        user_repository=UserRepository,
        emails=None,
    ):
        self._payment_repository = payment_repository
        self._refund_repository = refund_repository
        self._user_repository = user_repository
        self._emails = emails or PaymentEmails()

    def payment_received(self, payment):
        self._notify_customer(self._emails.send_payment_received, payment)

    def payment_failed(self, payment):
        self._notify_customer(self._emails.send_payment_failed, payment)

    def duplicate_payment(self, payment):
        self._alert_admins(payment.id, DUPLICATE_PAYMENT_ALERT)

    def refund_needs_attention(self, payment):
        self._alert_admins(payment.id, REFUND_ALERT)

    def refund_updated(self, refund, source):
        if refund.status == RefundStatus.FAILED:
            if source != TransactionSource.ADMIN:
                self._alert_admins(refund.payment_id, REFUND_ALERT)
            return
        is_complete = refund.status == RefundStatus.PROCESSED
        send = self._emails.send_refund_completed if is_complete else self._emails.send_refund_started
        self._after_commit(lambda: send(self._refund_repository.get_with_payment(refund.id)))

    def _notify_customer(self, send, payment):
        self._after_commit(lambda: send(self._payment_repository.get_by_id(payment.id)))

    def _alert_admins(self, payment_id, summary):
        self._after_commit(lambda: self._send_alerts(payment_id, summary))

    def _send_alerts(self, payment_id, summary):
        payment = self._payment_repository.get_by_id(payment_id)
        for admin in self._user_repository.list_active_admins():
            self._after_commit(lambda admin=admin: self._emails.send_payment_alert(admin, payment, summary))

    @staticmethod
    def _after_commit(send):
        transaction.on_commit(send, robust=True)
