from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

from config import env
from configure import env_config
from configure.env_config import AppEnvironment

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

APP_ENV = env_config.get_app_environment()

SECRET_KEY = env.get_required_str("SECRET_KEY")

DEBUG = env.get_bool("DEBUG", default=False)

ALLOWED_HOSTS = env.get_list("ALLOWED_HOSTS")
CORS_ALLOWED_ORIGINS = env.get_list("CORS_ALLOWED_ORIGINS")


# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Installed APPS
    'rest_framework',
    'corsheaders',
    
    # APPS
    'src.users_app',
    'src.shops_app',
    'src.products_app',
    'src.inventory_app',
    'src.customers_app',
    'src.cart_app',
    'src.notifications_app',
    'src.delivery_app',
    'src.orders_app',
    'src.payments_app',
    'src.coupons_app',
    'src.reviews_app',
    'src.returns_app',
    'src.wishlist_app',
    'src.ai_app',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = env_config.get_databases(APP_ENV, BASE_DIR / "db.sqlite3")


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

FILE_UPLOAD_PERMISSIONS = 0o644

PRODUCT_IMAGE_MIN_DIMENSION = env.get_int("PRODUCT_IMAGE_MIN_DIMENSION", 600)
PRODUCT_IMAGE_MAX_DIMENSION = env.get_int("PRODUCT_IMAGE_MAX_DIMENSION", 1200)
PRODUCT_IMAGE_THUMBNAIL_DIMENSION = env.get_int("PRODUCT_IMAGE_THUMBNAIL_DIMENSION", 400)
PRODUCT_IMAGE_QUALITY = env.get_int("PRODUCT_IMAGE_QUALITY", 88)
PRODUCT_IMAGE_STORAGE = env_config.get_image_storage_provider(APP_ENV)

CLOUDINARY_CLOUD_NAME = env.get_str("CLOUD_NAME", "")
CLOUDINARY_API_KEY = env.get_str("API_KEY", "")
CLOUDINARY_API_SECRET = env.get_str("API_SECRET", "")
CLOUDINARY_TIMEOUT = env.get_int("CLOUDINARY_TIMEOUT", 30)


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

smtp_email_backend = "django.core.mail.backends.smtp.EmailBackend"
console_email_backend = "django.core.mail.backends.console.EmailBackend"

email_backend = env.get_str(
    "EMAIL_BACKEND",
    console_email_backend if DEBUG else smtp_email_backend,
)

email_timeout = env.get_int("EMAIL_TIMEOUT", 10)

smtp_mailer_options = {
    "host": env.get_str("EMAIL_HOST", "localhost"),
    "port": env.get_int("EMAIL_PORT", 587),
    "username": env.get_str("EMAIL_HOST_USER", ""),
    "password": env.get_str("EMAIL_HOST_PASSWORD", ""),
    "use_tls": env.get_bool("EMAIL_USE_TLS", default=True),
    "timeout": email_timeout,
}

MAILERS = {
    "default": {
        "BACKEND": email_backend,
        "OPTIONS": smtp_mailer_options if email_backend == smtp_email_backend else {},
    },
}

DEFAULT_FROM_EMAIL = env.get_str("DEFAULT_FROM_EMAIL", "no-reply@shopsphere.local")

RESEND_API_KEY = env.get_str("RESEND_API_KEY", "")

RESEND_TIMEOUT = email_timeout

EMAIL_SEND_IN_BACKGROUND = env.get_bool("EMAIL_SEND_IN_BACKGROUND", default=APP_ENV == AppEnvironment.PROD)

EMAIL_QUEUE_ENABLED = env.get_bool("EMAIL_QUEUE_ENABLED", default=APP_ENV == AppEnvironment.PROD)
UPSTASH_REDIS_REST_URL = env.get_str("UPSTASH_REDIS_REST_URL", "").rstrip("/")
UPSTASH_REDIS_REST_TOKEN = env.get_str("UPSTASH_REDIS_REST_TOKEN", "")
env_config.require_email_queue_settings(EMAIL_QUEUE_ENABLED, UPSTASH_REDIS_REST_URL, UPSTASH_REDIS_REST_TOKEN)

EMAIL_QUEUE_STREAM = env.get_str("EMAIL_QUEUE_STREAM", f"haatika:{APP_ENV.lower()}:emails")
EMAIL_QUEUE_GROUP = env.get_str("EMAIL_QUEUE_GROUP", "email-workers")
EMAIL_QUEUE_REQUEST_TIMEOUT = env.get_int("EMAIL_QUEUE_REQUEST_TIMEOUT", 5)
EMAIL_QUEUE_POLL_INTERVAL = env.get_int("EMAIL_QUEUE_POLL_INTERVAL", 10)
EMAIL_QUEUE_BATCH_SIZE = env.get_int("EMAIL_QUEUE_BATCH_SIZE", 10)
EMAIL_QUEUE_RETRY_DELAYS = env.get_int_list("EMAIL_QUEUE_RETRY_DELAYS", "5,30,120,600")
EMAIL_QUEUE_CLAIM_IDLE_SECONDS = env.get_int("EMAIL_QUEUE_CLAIM_IDLE_SECONDS", 300)
EMAIL_QUEUE_DEDUP_TTL_SECONDS = env.get_int("EMAIL_QUEUE_DEDUP_TTL_SECONDS", 7 * 24 * 3600)

FRONTEND_BASE_URL = env.get_str("FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")


RAZORPAY_TEST_MODE_ENABLED = APP_ENV == AppEnvironment.DEV
RAZORPAY_KEY_ID = env.get_str("RAZORPAY_TEST_API_KEY", "")
RAZORPAY_KEY_SECRET = env.get_str("RAZORPAY_TEST_API_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = env.get_str("RAZORPAY_WEBHOOK_SECRET", "")
RAZORPAY_TIMEOUT = env.get_int("RAZORPAY_TIMEOUT", 15)

RETURN_WINDOW_DAYS = env.get_int("RETURN_WINDOW_DAYS", 7)


AI_ENABLED = env.get_bool("AI_ENABLED", default=False)
NVIDIA_API_KEY = env.get_str("NVIDIA_API_KEY", "")
NVIDIA_API_URL = env.get_str("NVIDIA_API_URL", "https://integrate.api.nvidia.com/v1/chat/completions")
NVIDIA_MODEL = env.get_str("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b")
AI_REQUEST_TIMEOUT = env.get_int("AI_REQUEST_TIMEOUT", 20)
AI_MAX_TOKENS = env.get_int("AI_MAX_TOKENS", 1024)
AI_TEMPERATURE = env.get_float("AI_TEMPERATURE", 1.0)
env_config.require_ai_settings(NVIDIA_API_URL, AI_TEMPERATURE, AI_REQUEST_TIMEOUT, AI_MAX_TOKENS)

BUSINESS_TIME_ZONE = env.get_str("BUSINESS_TIME_ZONE", "Asia/Kolkata")

CACHES = env_config.get_caches()

CATALOG_CACHE_SECONDS = {
    "home": env.get_int("CATALOG_CACHE_HOME_SECONDS", 60),
    "categories": env.get_int("CATALOG_CACHE_CATEGORIES_SECONDS", 600),
    "product_list": env.get_int("CATALOG_CACHE_PRODUCT_LIST_SECONDS", 60),
    "product_detail": env.get_int("CATALOG_CACHE_PRODUCT_DETAIL_SECONDS", 60),
}


AUTH_USER_MODEL = "users_app.User"

PASSWORD_RESET_TIMEOUT = env.get_int("PASSWORD_RESET_TIMEOUT", 3600)

GOOGLE_CLIENT_ID = env.get_str("GOOGLE_CLIENT_ID", "")
GOOGLE_REQUEST_TIMEOUT = env.get_int("GOOGLE_REQUEST_TIMEOUT", 10)

PASSWORD_RESET_FRONTEND_URL = env.get_str(
    "PASSWORD_RESET_FRONTEND_URL",
    "http://localhost:3000/reset-password",
)


THROTTLE_DEFAULT_RATES = {
    "login": "10/minute",
    "login_email": "20/hour",
    "google_login": "10/minute",
    "google_link": "5/hour",
    "registration": "20/hour",
    "password_reset": "5/hour",
    "password_reset_email": "3/hour",
    "password_reset_confirm": "10/hour",
    "change_password": "5/hour",
    "account_deletion": "5/hour",
    "order_create": "20/hour",
    "payment_initiate": "20/hour",
    "payment_sync": "30/hour",
    "image_upload": "60/hour",
    "review_write": "10/hour",
    "return_request": "10/day",
    "ai_assistant": "20/hour",
    "ai_search": "30/hour",
    "ai_description": "20/hour",
    "ai_review_summary": "20/hour",
    "ai_recommendation": "20/hour",
    "ai_insights": "10/hour",
    "ai_daily": "100/day",
    "ai_guest_daily": "30/day",
    "ai_guest_total": "1000/day",
}


REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        scope: env.get_str(f"THROTTLE_RATE_{scope.upper()}", rate) for scope, rate in THROTTLE_DEFAULT_RATES.items()
    },
    "NUM_PROXIES": env.get_int("THROTTLE_NUM_PROXIES", 1),
    "EXCEPTION_HANDLER": "src.common.exception_handler.api_exception_handler",
}


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=env.get_int("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", 15),
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=env.get_int("JWT_REFRESH_TOKEN_LIFETIME_DAYS", 7),
    ),
    "SIGNING_KEY": env.get_str("JWT_SIGNING_KEY", SECRET_KEY),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "CHECK_REVOKE_TOKEN": True,
}