from django.apps import AppConfig


class ProductsAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "src.products_app"

    def ready(self):
        from src.products_app.signals import connect_catalog_invalidation

        connect_catalog_invalidation()
