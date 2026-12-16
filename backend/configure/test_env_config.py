import os
from pathlib import Path
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.test import SimpleTestCase

from configure.env_config import (
    POSTGRES_SETTINGS,
    AppEnvironment,
    get_app_environment,
    get_caches,
    get_databases,
    get_image_storage_provider,
)

SQLITE_PATH = Path("db.sqlite3")
SECRET_PASSWORD = "not-a-real-password"
SUPABASE_ENV = {
    "DB_HOST": "aws-0-ap-south-1.pooler.supabase.com",
    "DB_PORT": "5432",
    "DB_NAME": "postgres",
    "DB_USER": "postgres.projectref",
    "DB_PASSWORD": SECRET_PASSWORD,
}
NO_DATABASE_ENV = {variable: "" for _, variable in POSTGRES_SETTINGS}


def environment(**values):
    return mock.patch.dict(os.environ, {**NO_DATABASE_ENV, **values})


class AppEnvironmentSelectionTests(SimpleTestCase):

    def test_missing_app_env_defaults_to_dev(self):
        with environment(APP_ENV=""):
            self.assertEqual(get_app_environment(), AppEnvironment.DEV)

    def test_app_env_is_case_insensitive(self):
        for value, expected in (("dev", AppEnvironment.DEV), ("Prod", AppEnvironment.PROD), ("PROD", AppEnvironment.PROD)):
            with self.subTest(value=value), environment(APP_ENV=value):
                self.assertEqual(get_app_environment(), expected)

    def test_unsupported_app_env_is_rejected(self):
        with environment(APP_ENV="STAGING"), self.assertRaisesMessage(ImproperlyConfigured, "DEV, PROD"):
            get_app_environment()


class DatabaseSelectionTests(SimpleTestCase):

    def test_dev_uses_sqlite_without_database_credentials(self):
        with environment():
            databases = get_databases(AppEnvironment.DEV, SQLITE_PATH)

        self.assertEqual(databases["default"], {"ENGINE": "django.db.backends.sqlite3", "NAME": SQLITE_PATH})

    def test_missing_app_env_selects_sqlite(self):
        with environment(APP_ENV=""):
            databases = get_databases(get_app_environment(), SQLITE_PATH)

        self.assertEqual(databases["default"]["ENGINE"], "django.db.backends.sqlite3")

    def test_prod_uses_supabase_postgres_with_ssl(self):
        with environment(**SUPABASE_ENV):
            database = get_databases(AppEnvironment.PROD, SQLITE_PATH)["default"]

        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["HOST"], SUPABASE_ENV["DB_HOST"])
        self.assertEqual(database["PORT"], 5432)
        self.assertEqual(database["NAME"], "postgres")
        self.assertEqual(database["USER"], SUPABASE_ENV["DB_USER"])
        self.assertEqual(database["PASSWORD"], SECRET_PASSWORD)
        self.assertEqual(database["OPTIONS"], {"sslmode": "require"})

    def test_prod_keeps_connections_open_with_health_checks_by_default(self):
        with environment(**SUPABASE_ENV):
            database = get_databases(AppEnvironment.PROD, SQLITE_PATH)["default"]

        self.assertEqual(database["CONN_MAX_AGE"], 60)
        self.assertIs(database["CONN_HEALTH_CHECKS"], True)

    def test_connection_lifetime_and_health_checks_are_configurable(self):
        with environment(**SUPABASE_ENV, DB_CONN_MAX_AGE="0", DB_CONN_HEALTH_CHECKS="false"):
            database = get_databases(AppEnvironment.PROD, SQLITE_PATH)["default"]

        self.assertEqual(database["CONN_MAX_AGE"], 0)
        self.assertIs(database["CONN_HEALTH_CHECKS"], False)

    def test_negative_connection_lifetime_is_rejected(self):
        with environment(**SUPABASE_ENV, DB_CONN_MAX_AGE="-1"), self.assertRaisesMessage(
            ImproperlyConfigured, "DB_CONN_MAX_AGE"
        ):
            get_databases(AppEnvironment.PROD, SQLITE_PATH)

    def test_prod_with_missing_credentials_fails_without_falling_back(self):
        incomplete = {**SUPABASE_ENV, "DB_HOST": "", "DB_PASSWORD": ""}
        with environment(**incomplete), self.assertRaises(ImproperlyConfigured) as raised:
            get_databases(AppEnvironment.PROD, SQLITE_PATH)

        message = str(raised.exception)
        self.assertIn("DB_HOST", message)
        self.assertIn("DB_PASSWORD", message)
        self.assertNotIn("DB_USER", message)

    def test_prod_with_no_credentials_lists_every_variable(self):
        with environment(), self.assertRaises(ImproperlyConfigured) as raised:
            get_databases(AppEnvironment.PROD, SQLITE_PATH)

        for _, variable in POSTGRES_SETTINGS:
            self.assertIn(variable, str(raised.exception))

    def test_invalid_port_is_rejected_without_exposing_password(self):
        with environment(**{**SUPABASE_ENV, "DB_PORT": "abc"}), self.assertRaises(ImproperlyConfigured) as raised:
            get_databases(AppEnvironment.PROD, SQLITE_PATH)

        self.assertIn("DB_PORT", str(raised.exception))
        self.assertNotIn(SECRET_PASSWORD, str(raised.exception))

    def test_test_suite_runs_on_sqlite_in_dev(self):
        self.assertEqual(connection.vendor, "sqlite")


class ImageStorageProviderTests(SimpleTestCase):

    def provider(self, app_environment, value=""):
        with mock.patch.dict(os.environ, {"PRODUCT_IMAGE_STORAGE": value}):
            return get_image_storage_provider(app_environment)

    def test_default_depends_on_the_environment(self):
        self.assertEqual(self.provider(AppEnvironment.DEV), "local")
        self.assertEqual(self.provider(AppEnvironment.PROD), "cloudinary")

    def test_explicit_value_wins(self):
        self.assertEqual(self.provider(AppEnvironment.DEV, "Cloudinary"), "cloudinary")
        self.assertEqual(self.provider(AppEnvironment.PROD, "local"), "local")

    def test_unknown_provider_stops_startup(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "PRODUCT_IMAGE_STORAGE"):
            self.provider(AppEnvironment.DEV, "ftp")


class CacheSelectionTests(SimpleTestCase):

    def caches_for(self, **values):
        with mock.patch.dict(os.environ, {"CACHE_BACKEND": "", "CATALOG_CACHE_MAX_ENTRIES": "", **values}):
            return get_caches()

    def test_catalog_cache_is_separate_from_the_default_cache_in_memory(self):
        caches = self.caches_for()

        self.assertEqual(caches["default"], {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"})
        self.assertEqual(caches["catalog"]["BACKEND"], "django.core.cache.backends.locmem.LocMemCache")
        self.assertEqual(caches["catalog"]["LOCATION"], "catalog")
        self.assertEqual(caches["catalog"]["OPTIONS"], {"MAX_ENTRIES": 1000})

    def test_database_backend_uses_a_separate_catalog_table(self):
        caches = self.caches_for(CACHE_BACKEND="database", CATALOG_CACHE_MAX_ENTRIES="250")

        self.assertEqual(caches["default"]["LOCATION"], "django_cache")
        self.assertEqual(caches["catalog"]["BACKEND"], "django.core.cache.backends.db.DatabaseCache")
        self.assertEqual(caches["catalog"]["LOCATION"], "django_catalog_cache")
        self.assertEqual(caches["catalog"]["OPTIONS"], {"MAX_ENTRIES": 250})
