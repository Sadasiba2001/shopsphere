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


def require_email_queue_settings(enabled, upstash_url, upstash_token):
    if not enabled:
        return
    missing = [name for name, value in (
        ("UPSTASH_REDIS_REST_URL", upstash_url),
        ("UPSTASH_REDIS_REST_TOKEN", upstash_token),
    ) if not value]
    if missing:
        raise ImproperlyConfigured(f"EMAIL_QUEUE_ENABLED=True requires: {', '.join(missing)}.")
    if not upstash_url.startswith("https://"):
        raise ImproperlyConfigured("UPSTASH_REDIS_REST_URL must be the https:// REST URL from the Upstash console.")


class ImageStorageProvider(StrEnum):
    LOCAL = "local"
    CLOUDINARY = "cloudinary"


def get_image_storage_provider(app_environment):
    default = ImageStorageProvider.CLOUDINARY if app_environment == AppEnvironment.PROD else ImageStorageProvider.LOCAL
    value = env.get_str("PRODUCT_IMAGE_STORAGE", default).lower()
    try:
        return ImageStorageProvider(value)
    except ValueError as error:
        allowed = ", ".join(ImageStorageProvider)
        raise ImproperlyConfigured(
            f"The PRODUCT_IMAGE_STORAGE environment variable must be one of: {allowed}."
        ) from error
