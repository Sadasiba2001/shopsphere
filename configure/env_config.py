from enum import StrEnum

from django.core.exceptions import ImproperlyConfigured

from config import env

POSTGRES_SETTINGS = (
    ("HOST", "DB_HOST"),
    ("PORT", "DB_PORT"),
    ("NAME", "DB_NAME"),
    ("USER", "DB_USER"),
    ("PASSWORD", "DB_PASSWORD"),
)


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


def get_databases(app_environment, sqlite_path):
    if app_environment == AppEnvironment.DEV:
        return {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": sqlite_path}}
    return {"default": _postgres_database()}


def _postgres_database():
    missing = [variable for _, variable in POSTGRES_SETTINGS if not env.get_str(variable, "")]
    if missing:
        raise ImproperlyConfigured(
            f"APP_ENV=PROD requires these database environment variables: {', '.join(missing)}."
        )
    database = {setting: env.get_str(variable, "") for setting, variable in POSTGRES_SETTINGS}
    database["PORT"] = env.get_int("DB_PORT", None)
    return {
        "ENGINE": "django.db.backends.postgresql",
        **database,
        "OPTIONS": {"sslmode": "require"},
    }
