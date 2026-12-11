from django.db import transaction

from src.notifications_app.services.return_emails import ReturnEmails
from src.returns_app.models import ReturnStatus
from src.returns_app.repositories.return_repository import ReturnRepository


class ReturnNotificationService:

    def __init__(self, return_repository=ReturnRepository, emails=None):
        self._return_repository = return_repository
        emails = emails or ReturnEmails()
        self._senders = {
            ReturnStatus.REQUESTED: (emails.send_requested_to_seller,),
            ReturnStatus.APPROVED: (emails.send_approved_to_customer, emails.send_approved_to_seller),
            ReturnStatus.REJECTED: (emails.send_rejected_to_customer,),
        }

    def status_changed(self, return_id, status, note=""):
        for send in self._senders.get(status, ()):
            transaction.on_commit(
                lambda send=send: send(self._return_repository.get_by_id(return_id), note),
                robust=True,
            )
