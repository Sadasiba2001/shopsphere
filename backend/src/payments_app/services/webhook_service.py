import hashlib
import json
import logging

from django.db import transaction

from src.payments_app.exceptions import InvalidWebhookPayload, InvalidWebhookSignature, PaymentDetailsMismatch
from src.payments_app.models import GATEWAY_ID_LENGTH, TransactionSource, WebhookEventStatus
from src.payments_app.repositories.payment_repository import PaymentRepository
from src.payments_app.repositories.refund_repository import RefundRepository
from src.payments_app.repositories.webhook_event_repository import WebhookEventRepository
from src.payments_app.services.payment_policy import to_paise
from src.payments_app.services.payment_settlement_service import PaymentSettlementService
from src.payments_app.services.razorpay_gateway import RazorpayGateway
from src.payments_app.services.refund_service import RefundService

logger = logging.getLogger(__name__)

PAYMENT_EVENTS = frozenset({"payment.captured", "payment.failed"})
REFUND_EVENTS = frozenset({"refund.created", "refund.processed", "refund.failed"})
DUPLICATE_EVENT = "DUPLICATE"


class RazorpayWebhookService:

    def __init__(
        self,
        gateway=None,
        payment_repository=PaymentRepository,
        refund_repository=RefundRepository,
        event_repository=WebhookEventRepository,
        settlement_service=None,
        refund_service=None,
    ):
        self._gateway = gateway or RazorpayGateway()
        self._payment_repository = payment_repository
        self._refund_repository = refund_repository
        self._event_repository = event_repository
        self._settlement_service = settlement_service or PaymentSettlementService()
        self._refund_service = refund_service or RefundService(gateway=self._gateway)

    def handle(self, raw_body, signature, event_id):
        if not self._gateway.is_valid_webhook_signature(raw_body, signature):
            raise InvalidWebhookSignature()
        payload = self._parse(raw_body)
        event_type = str(payload.get("event", ""))[:GATEWAY_ID_LENGTH]
        event_id = (event_id or hashlib.sha256(raw_body).hexdigest())[:GATEWAY_ID_LENGTH]
        with transaction.atomic():
            event = self._event_repository.create_if_new(event_id, event_type)
            if event is None:
                return DUPLICATE_EVENT
            status, payment = self._dispatch(event_type, payload)
            self._event_repository.update(event, status, payment)
        return status

    @staticmethod
    def _parse(raw_body):
        try:
            payload = json.loads(raw_body)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise InvalidWebhookPayload() from error
        if not isinstance(payload, dict):
            raise InvalidWebhookPayload()
        return payload

    def _dispatch(self, event_type, payload):
        if event_type in PAYMENT_EVENTS:
            return self._handle_payment(self._entity(payload, "payment"))
        if event_type in REFUND_EVENTS:
            return self._handle_refund(self._entity(payload, "refund"))
        return WebhookEventStatus.IGNORED, None

    @staticmethod
    def _entity(payload, name):
        entity = payload
        for key in ("payload", name, "entity"):
            entity = entity.get(key) if isinstance(entity, dict) else None
        if not isinstance(entity, dict) or not entity.get("id"):
            raise InvalidWebhookPayload()
        return entity

    def _handle_payment(self, entity):
        payment = self._payment_repository.find_by_razorpay_order_id(entity.get("order_id"))
        if payment is None:
            return WebhookEventStatus.IGNORED, None
        try:
            self._settlement_service.apply_gateway_payment(payment, entity, TransactionSource.WEBHOOK)
        except PaymentDetailsMismatch:
            return WebhookEventStatus.REJECTED, payment
        return WebhookEventStatus.PROCESSED, payment

    def _handle_refund(self, entity):
        refund = self._refund_repository.find_for_gateway_refund(entity["id"], entity.get("receipt"))
        if refund is None:
            return self._record_dashboard_refund(entity)
        payment = refund.payment
        if entity.get("payment_id") != payment.razorpay_payment_id or entity.get("amount") != to_paise(refund.amount):
            logger.warning("Refund webhook details did not match refund %s", refund.reference)
            return WebhookEventStatus.REJECTED, payment
        self._refund_service.apply_gateway_refund(refund, entity, TransactionSource.WEBHOOK)
        return WebhookEventStatus.PROCESSED, payment

    def _record_dashboard_refund(self, entity):
        payment = self._payment_repository.find_by_razorpay_payment_id(entity.get("payment_id"))
        if payment is None:
            return WebhookEventStatus.IGNORED, None
        refund = self._refund_service.record_gateway_refund(payment, entity, TransactionSource.WEBHOOK)
        return WebhookEventStatus.IGNORED if refund is None else WebhookEventStatus.PROCESSED, payment
