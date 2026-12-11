from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from src.common.exceptions import (
    AuthenticationError,
    BadGatewayError,
    ConflictError,
    DomainError,
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
    ServiceUnavailableError,
)
from src.common.responses import error_body

VALIDATION_FAILED_MESSAGE = "Validation failed."
BEARER_AUTHENTICATE_HEADER = 'Bearer realm="api"'

DOMAIN_ERROR_STATUS_CODES = (
    (InvalidInputError, status.HTTP_400_BAD_REQUEST),
    (AuthenticationError, status.HTTP_401_UNAUTHORIZED),
    (ForbiddenError, status.HTTP_403_FORBIDDEN),
    (NotFoundError, status.HTTP_404_NOT_FOUND),
    (ConflictError, status.HTTP_409_CONFLICT),
    (BadGatewayError, status.HTTP_502_BAD_GATEWAY),
    (ServiceUnavailableError, status.HTTP_503_SERVICE_UNAVAILABLE),
)


def api_exception_handler(exc, context):
    if isinstance(exc, DomainError):
        return _domain_error_response(exc)

    response = exception_handler(exc, context)
    if response is None:
        return None
    response.data = _framework_error_body(exc, response.data)
    return response


def _domain_error_response(error):
    status_code = _status_code_for(error)
    headers = {}
    if status_code == status.HTTP_401_UNAUTHORIZED:
        headers["WWW-Authenticate"] = BEARER_AUTHENTICATE_HEADER
    retry_after = getattr(error, "retry_after", None)
    if retry_after:
        headers["Retry-After"] = str(retry_after)
    return Response(error_body(error.message, error.errors), status=status_code, headers=headers or None)


def _status_code_for(error):
    for error_class, status_code in DOMAIN_ERROR_STATUS_CODES:
        if isinstance(error, error_class):
            return status_code
    return status.HTTP_400_BAD_REQUEST


def _framework_error_body(exc, data):
    if isinstance(exc, ValidationError):
        errors = data if isinstance(data, dict) else {"non_field_errors": data}
        return error_body(VALIDATION_FAILED_MESSAGE, errors)
    detail = data.get("detail", "") if isinstance(data, dict) else data
    return error_body(str(detail))
