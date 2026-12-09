from enum import StrEnum

from django.core.exceptions import ImproperlyConfigured

from config import env


class AppEnvironment(StrEnum):
    DEV = "DEV"
    PROD = "PROD"


def get_app_environment():
    value = env.get_str("APP_ENV", AppEnvironment.DEV).upper()
    try:
        return AppEnvironment(value)
    except ValueError as error:
        allowed = ", ".join(AppEnvironment)
        raise ImproperlyConfigured(f"The APP_ENV environment variable must be one of: {allowed}.") from error
