from django.db.models import Count, Q
from django.utils import timezone

from src.notifications_app.models import EmailOutbox

Status = EmailOutbox.Status
OUTSTANDING_STATUSES = (Status.PENDING, Status.QUEUED)


class EmailOutboxRepository:

    @staticmethod
    def create(**fields):
        return EmailOutbox.objects.create(**fields)

    @staticmethod
    def get(message_id):
        return EmailOutbox.objects.filter(id=message_id).first()

    @staticmethod
    def lock_pending(message_id):
        return EmailOutbox.objects.select_for_update(skip_locked=True).filter(
            id=message_id,
            status=Status.PENDING,
        ).first()

    @staticmethod
    def lock_pending_batch(limit):
        return list(EmailOutbox.objects.select_for_update(skip_locked=True).filter(status=Status.PENDING)[:limit])

    @staticmethod
    def has_outstanding():
        return EmailOutbox.objects.filter(status__in=OUTSTANDING_STATUSES).exists()

    @staticmethod
    def list_failed(message_ids=None):
        rows = EmailOutbox.objects.filter(status=Status.FAILED)
        return list(rows if message_ids is None else rows.filter(id__in=message_ids))

    @staticmethod
    def mark_queued(message_id):
        EmailOutbox.objects.filter(id=message_id, status=Status.PENDING).update(
            status=Status.QUEUED,
            queued_at=timezone.now(),
        )

    @staticmethod
    def mark_sent(message_id, provider_message_id, attempts):
        EmailOutbox.objects.filter(id=message_id).update(
            status=Status.SENT,
            provider_message_id=provider_message_id,
            attempts=attempts,
            last_error="",
            html="",
            text="",
            sent_at=timezone.now(),
        )

    @staticmethod
    def record_failure(message_id, attempts, error, final):
        changes = {"attempts": attempts, "last_error": error[:255]}
        if final:
            changes["status"] = Status.FAILED
        EmailOutbox.objects.filter(id=message_id).exclude(status=Status.SENT).update(**changes)

    @staticmethod
    def mark_pending_again(message_id):
        return EmailOutbox.objects.filter(id=message_id, status=Status.FAILED).update(
            status=Status.PENDING,
            attempts=0,
            last_error="",
            queued_at=None,
        )

    @staticmethod
    def status_counts():
        return EmailOutbox.objects.aggregate(
            **{status.value: Count("id", filter=Q(status=status)) for status in Status},
            retrying=Count("id", filter=Q(status=Status.QUEUED, attempts__gt=0)),
        )
