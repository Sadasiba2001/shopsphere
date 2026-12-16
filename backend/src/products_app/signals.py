from django.contrib.auth import get_user_model
from django.db.models.signals import post_delete, post_save

from src.common.catalog_cache import catalog_cache

USER_VISIBILITY_FIELDS = frozenset({"is_active"})


def invalidate_catalog(**kwargs):
    catalog_cache.invalidate()


def invalidate_catalog_for_user(created=False, update_fields=None, **kwargs):
    if created:
        return
    if update_fields is None or USER_VISIBILITY_FIELDS & set(update_fields):
        catalog_cache.invalidate()


def connect_catalog_invalidation():
    from src.inventory_app.models import Inventory
    from src.products_app.models import Category, Product, ProductImage, ProductVariant
    from src.reviews_app.models import ProductReview
    from src.shops_app.models import Shop

    for model in (Category, Product, ProductVariant, ProductImage, Inventory, ProductReview, Shop):
        post_save.connect(invalidate_catalog, sender=model, dispatch_uid=f"catalog-save-{model._meta.label}")
        post_delete.connect(invalidate_catalog, sender=model, dispatch_uid=f"catalog-delete-{model._meta.label}")
    post_save.connect(invalidate_catalog_for_user, sender=get_user_model(), dispatch_uid="catalog-save-user")
