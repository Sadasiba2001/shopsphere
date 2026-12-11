from django.conf import settings

from src.notifications_app.services.email_outbox_dispatcher import EmailOutboxDispatcher
from src.notifications_app.services.email_stream import EmailStream
from src.notifications_app.services.upstash_client import UpstashRestClient


def build_email_stream():
    client = UpstashRestClient(
        settings.UPSTASH_REDIS_REST_URL,
        settings.UPSTASH_REDIS_REST_TOKEN,
        settings.EMAIL_QUEUE_REQUEST_TIMEOUT,
    )
    return EmailStream(
        client,
        settings.EMAIL_QUEUE_STREAM,
        settings.EMAIL_QUEUE_GROUP,
        settings.EMAIL_QUEUE_DEDUP_TTL_SECONDS,
    )


def build_dispatcher(stream=None):
    return EmailOutboxDispatcher(stream or build_email_stream())
