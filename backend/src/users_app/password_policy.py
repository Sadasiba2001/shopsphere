from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


def collect_password_errors(password, user=None):
    try:
        validate_password(password, user=user)
    except ValidationError as error:
        return list(error.messages)
    return []
