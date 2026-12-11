from django.db import IntegrityError, transaction

from src.payments_app.models import WebhookEvent


class WebhookEventRepository:

    @staticmethod
    def create_if_new(event_id, event_type):
        try:
            with transaction.atomic():
                return WebhookEvent.objects.create(event_id=event_id, event_type=event_type)
        except IntegrityError:
            return None

    @staticmethod
    def update(event, status, payment=None):
        event.status = status
        event.payment = payment
        event.save(update_fields=["status", "payment"])
        return event
