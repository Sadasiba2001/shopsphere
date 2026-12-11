from src.common.exceptions import (
    BadGatewayError,
    ConflictError,
    InvalidInputError,
    NotFoundError,
    ServiceUnavailableError,
)


class PaymentNotFound(NotFoundError):
    default_message = "Payment not found."


class OrderNotPayable(ConflictError):
    default_message = "This order cannot be paid."


class OrderAlreadyPaid(ConflictError):
    default_message = "This order has already been paid."


class InvalidPaymentSignature(InvalidInputError):
    default_message = "Payment signature verification failed."


class PaymentDetailsMismatch(ConflictError):
    default_message = "Payment details do not match this payment."


class PaymentNotRefundable(ConflictError):
    default_message = "Only successful payments can be refunded."


class RefundNotFound(NotFoundError):
    default_message = "Refund not found."


class RefundNotRetryable(ConflictError):
    default_message = "Only failed refunds can be retried."


class RefundStillInProgress(ConflictError):
    default_message = "This refund was requested a moment ago. Check its status again in a few minutes."


class InvalidRefundAmount(InvalidInputError):
    default_message = "Refund amount exceeds the refundable amount."
    field = "amount"


class InvalidWebhookSignature(InvalidInputError):
    default_message = "Webhook signature verification failed."


class InvalidWebhookPayload(InvalidInputError):
    default_message = "Webhook payload is invalid."


class PaymentGatewayNotConfigured(ServiceUnavailableError):
    default_message = "Online payments are not configured."


class PaymentGatewayError(BadGatewayError):
    default_message = "The payment gateway could not process the request."


class PaymentGatewayRejected(PaymentGatewayError):
    pass


class PaymentGatewayUnreachable(PaymentGatewayError):
    default_message = "The payment gateway could not be reached. Please try again."
