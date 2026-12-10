import logging
from dataclasses import dataclass

import razorpay
import requests
from django.conf import settings
from razorpay.errors import BadRequestError, GatewayError, ServerError, SignatureVerificationError

from src.payments_app.exceptions import (
    PaymentGatewayNotConfigured,
    PaymentGatewayRejected,
    PaymentGatewayUnreachable,
)

logger = logging.getLogger(__name__)

TEST_KEY_PREFIX = "rzp_test_"
REFUND_PAGE_SIZE = 100
GATEWAY_REJECTION_ERRORS = (BadRequestError, GatewayError, ServerError)


@dataclass(frozen=True)
class RazorpayConfig:
    test_mode_enabled: bool
    key_id: str
    key_secret: str
    webhook_secret: str
    timeout: int

    @classmethod
    def from_settings(cls):
        return cls(
            test_mode_enabled=settings.RAZORPAY_TEST_MODE_ENABLED,
            key_id=settings.RAZORPAY_KEY_ID,
            key_secret=settings.RAZORPAY_KEY_SECRET,
            webhook_secret=settings.RAZORPAY_WEBHOOK_SECRET,
            timeout=settings.RAZORPAY_TIMEOUT,
        )

    def require_api_credentials(self):
        self._require_test_mode()
        if not self.key_id or not self.key_secret:
            raise PaymentGatewayNotConfigured("Razorpay API credentials are not configured.")
        if not self.key_id.startswith(TEST_KEY_PREFIX):
            raise PaymentGatewayNotConfigured("Only Razorpay Test Mode API keys are supported.")

    def require_webhook_secret(self):
        self._require_test_mode()
        if not self.webhook_secret:
            raise PaymentGatewayNotConfigured("Razorpay webhook secret is not configured.")

    def _require_test_mode(self):
        if not self.test_mode_enabled:
            raise PaymentGatewayNotConfigured("Razorpay Test Mode is disabled in this environment.")


class RazorpayGateway:

    def __init__(self, config=None):
        self._config = config or RazorpayConfig.from_settings()

    @property
    def key_id(self):
        self._config.require_api_credentials()
        return self._config.key_id

    def ensure_configured(self):
        self._config.require_api_credentials()

    def create_order(self, amount_paise, currency, receipt, notes):
        payload = {"amount": amount_paise, "currency": currency, "receipt": receipt, "notes": notes}
        return self._call("order.create", lambda client: client.order.create(payload, timeout=self._config.timeout))

    def fetch_payment(self, razorpay_payment_id):
        return self._call(
            "payment.fetch",
            lambda client: client.payment.fetch(razorpay_payment_id, timeout=self._config.timeout),
        )

    def list_order_payments(self, razorpay_order_id):
        return self._list(
            "order.payments",
            lambda client: client.order.payments(razorpay_order_id, timeout=self._config.timeout),
        )

    def list_refunds(self, razorpay_payment_id):
        return self._list(
            "payment.refunds",
            lambda client: client.payment.fetch_multiple_refund(
                razorpay_payment_id,
                {"count": REFUND_PAGE_SIZE},
                timeout=self._config.timeout,
            ),
        )

    def create_refund(self, razorpay_payment_id, amount_paise, receipt, notes):
        payload = {"amount": amount_paise, "receipt": receipt, "notes": notes}
        return self._call(
            "payment.refund",
            lambda client: client.payment.refund(razorpay_payment_id, payload, timeout=self._config.timeout),
        )

    def is_valid_payment_signature(self, razorpay_order_id, razorpay_payment_id, signature):
        parameters = {
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": signature,
        }
        try:
            return bool(self._client().utility.verify_payment_signature(parameters))
        except SignatureVerificationError:
            return False

    def is_valid_webhook_signature(self, raw_body, signature):
        self._config.require_webhook_secret()
        if not signature:
            return False
        try:
            body = raw_body.decode("utf-8")
            utility = razorpay.Client(auth=None).utility
            return bool(utility.verify_webhook_signature(body, signature, self._config.webhook_secret))
        except (SignatureVerificationError, UnicodeDecodeError):
            return False

    def _client(self):
        self._config.require_api_credentials()
        return razorpay.Client(auth=(self._config.key_id, self._config.key_secret))

    def _list(self, operation, request):
        return self._call(operation, request).get("items", [])

    def _call(self, operation, request):
        client = self._client()
        try:
            return request(client)
        except GATEWAY_REJECTION_ERRORS as error:
            logger.warning("Razorpay rejected %s: %s", operation, type(error).__name__)
            raise PaymentGatewayRejected(f"The payment gateway rejected the request: {error}") from error
        except requests.RequestException as error:
            logger.warning("Razorpay %s failed: %s", operation, type(error).__name__)
            raise PaymentGatewayUnreachable() from error
