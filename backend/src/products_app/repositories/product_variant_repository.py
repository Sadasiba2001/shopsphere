from django.db.models import Prefetch
from django.utils import timezone

from src.common.catalog_cache import catalog_cache
from src.products_app.models import ProductVariant


class ProductVariantRepository:

    @staticmethod
    def create(product_id, size="", color=""):
        return ProductVariant.objects.create(product_id=product_id, size=size, color=color)

    @classmethod
    def list_for_product(cls, product_id):
        return list(cls.with_stock().filter(product_id=product_id))

    @classmethod
    def get_for_product(cls, variant_id, product_id):
        return cls.with_stock().filter(pk=variant_id, product_id=product_id).first()

    @staticmethod
    def set_active(variant, is_active):
        variant.is_active = is_active
        ProductVariant.objects.filter(pk=variant.pk).update(is_active=is_active, updated_at=timezone.now())
        catalog_cache.invalidate()

    @staticmethod
    def delete(variant):
        variant.delete()

    @classmethod
    def prefetch(cls, lookup="variants"):
        return Prefetch(lookup, queryset=cls.with_stock())

    @staticmethod
    def with_stock():
        return ProductVariant.objects.select_related("inventory")
