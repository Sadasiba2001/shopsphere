import os

from django.core.exceptions import ImproperlyConfigured

TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


def _read(name):
    value = os.environ.get(name, "").strip()
    return value or None


def get_required_str(name):
    value = _read(name)
    if value is None:
        raise ImproperlyConfigured(f"The {name} environment variable is required.")
    return value


def get_str(name, default):
    value = _read(name)
    return default if value is None else value


def get_bool(name, default):
    value = _read(name)
    return default if value is None else value.lower() in TRUE_VALUES


def get_int(name, default):
    value = _read(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as error:
        raise ImproperlyConfigured(f"The {name} environment variable must be an integer.") from error


def get_float(name, default):
    value = _read(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError as error:
        raise ImproperlyConfigured(f"The {name} environment variable must be a number.") from error


def get_list(name, default=""):
    return [item.strip() for item in get_str(name, default).split(",") if item.strip()]


def get_int_list(name, default=""):
    try:
        return [int(item) for item in get_list(name, default)]
    except ValueError as error:
        raise ImproperlyConfigured(f"The {name} environment variable must be a comma-separated list of integers.") from error
