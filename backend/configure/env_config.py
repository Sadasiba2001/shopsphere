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

DEFAULT_CONN_MAX_AGE = 60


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
        "CONN_MAX_AGE": _connection_max_age(),
        "CONN_HEALTH_CHECKS": env.get_bool("DB_CONN_HEALTH_CHECKS", default=True),
        "OPTIONS": {"sslmode": "require"},
    }


def _connection_max_age():
    max_age = env.get_int("DB_CONN_MAX_AGE", DEFAULT_CONN_MAX_AGE)
    if max_age < 0:
        raise ImproperlyConfigured("DB_CONN_MAX_AGE must be 0 or more seconds.")
    return max_age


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


def require_ai_settings(api_url, temperature, timeout, max_tokens):
    if not api_url.startswith("https://"):
        raise ImproperlyConfigured("NVIDIA_API_URL must be an https:// URL.")
    if not 0 <= temperature <= 2:
        raise ImproperlyConfigured("AI_TEMPERATURE must be between 0 and 2.")
    if timeout <= 0 or max_tokens <= 0:
        raise ImproperlyConfigured("AI_REQUEST_TIMEOUT and AI_MAX_TOKENS must be greater than 0.")


class CacheBackend(StrEnum):
    LOCAL_MEMORY = "locmem"
    DATABASE = "database"


CACHE_TABLE = "django_cache"
CATALOG_CACHE_TABLE = "django_catalog_cache"
CATALOG_CACHE_LOCATION = "catalog"
DEFAULT_CATALOG_CACHE_MAX_ENTRIES = 1000

CACHE_BACKEND_PATHS = {
    CacheBackend.LOCAL_MEMORY: "django.core.cache.backends.locmem.LocMemCache",
    CacheBackend.DATABASE: "django.core.cache.backends.db.DatabaseCache",
}


def get_caches():
    value = env.get_str("CACHE_BACKEND", CacheBackend.LOCAL_MEMORY).lower()
    try:
        backend = CacheBackend(value)
    except ValueError as error:
        allowed = ", ".join(CacheBackend)
        raise ImproperlyConfigured(f"The CACHE_BACKEND environment variable must be one of: {allowed}.") from error
    shared = backend == CacheBackend.DATABASE
    default = {"BACKEND": CACHE_BACKEND_PATHS[backend]}
    if shared:
        default["LOCATION"] = CACHE_TABLE
    catalog = {
        "BACKEND": CACHE_BACKEND_PATHS[backend],
        "LOCATION": CATALOG_CACHE_TABLE if shared else CATALOG_CACHE_LOCATION,
        "OPTIONS": {"MAX_ENTRIES": env.get_int("CATALOG_CACHE_MAX_ENTRIES", DEFAULT_CATALOG_CACHE_MAX_ENTRIES)},
    }
    return {"default": default, "catalog": catalog}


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
