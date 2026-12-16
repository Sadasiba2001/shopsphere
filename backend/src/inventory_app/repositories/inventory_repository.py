from django.db.models import F, Q
from django.utils import timezone

from src.common.catalog_cache import catalog_cache
from src.common.ordering import apply_ordering
from src.inventory_app.models import Inventory
from src.products_app.repositories.category_repository import CategoryRepository

ORDERINGS = {
    "newest": ("-product__created_at", "-product_id", "variant_id"),
    "oldest": ("product__created_at", "product_id", "variant_id"),
    "name": ("product__name", "product_id", "variant_id"),
    "-name": ("-product__name", "-product_id", "variant_id"),
    "quantity": ("available_quantity", "product_id", "variant_id"),
    "-quantity": ("-available_quantity", "-product_id", "variant_id"),
}
LOW_STOCK_ORDERING = "quantity"


class InventoryRepository:

    @staticmethod
    def create(variant):
        return Inventory.objects.create(product_id=variant.product_id, variant=variant)

    @classmethod
    def get_by_variant(cls, product_id, variant_id):
        return cls._base_queryset().filter(product_id=product_id, variant_id=variant_id).first()

    @classmethod
    def list_active_for_product(cls, product_id):
        return list(cls._base_queryset().filter(product_id=product_id, variant__is_active=True))

    @staticmethod
    def exists_for_product(product_id):
        return Inventory.objects.filter(product_id=product_id).exists()

    @staticmethod
    def get_for_update(variant_id):
        return Inventory.objects.select_for_update().filter(variant_id=variant_id).first()

    @staticmethod
    def lock_many(variant_ids):
        return list(
            Inventory.objects.select_for_update()
            .filter(variant_id__in=variant_ids)
            .order_by("variant_id")
        )

    @staticmethod
    def compare_and_set_quantity(inventory_id, expected_quantity, new_quantity):
        updated_rows = Inventory.objects.filter(
            pk=inventory_id,
            available_quantity=expected_quantity,
        ).update(available_quantity=new_quantity, updated_at=timezone.now())
        if updated_rows:
            catalog_cache.invalidate()
        return updated_rows == 1

    @staticmethod
    def update_threshold(inventory, low_stock_threshold):
        inventory.low_stock_threshold = low_stock_threshold
        inventory.save(update_fields=["low_stock_threshold", "updated_at"])
        return inventory

    @staticmethod
    def delete_for_product(product_id):
        Inventory.objects.filter(product_id=product_id).delete()

    @staticmethod
    def delete_for_variant(variant_id):
        Inventory.objects.filter(variant_id=variant_id).delete()

    @staticmethod
    def available_quantities(variant_ids):
        return dict(
            Inventory.objects.filter(variant_id__in=variant_ids).values_list("variant_id", "available_quantity")
        )

    @classmethod
    def list_for_shop(cls, shop_id, filters):
        return cls._filtered(cls._base_queryset().filter(product__shop_id=shop_id), filters)

    @classmethod
    def list_all(cls, filters):
        return cls._filtered(cls._base_queryset(), filters)

    @staticmethod
    def _base_queryset():
        return Inventory.objects.select_related("variant", "product", "product__shop", "product__category")

    @staticmethod
    def _filtered(inventories, filters):
        inventories = inventories.filter(
            Q(variant__is_active=True) | Q(available_quantity__gt=0),
            product__archived_at__isnull=True,
        )
        search = filters.get("search")
        if search:
            inventories = inventories.filter(Q(product__name__icontains=search) | Q(product__sku__icontains=search))
        if filters.get("category") is not None:
            inventories = inventories.filter(
                product__category__in=CategoryRepository.with_descendants([filters["category"]])
            )
        if filters.get("shop") is not None:
            inventories = inventories.filter(product__shop_id=filters["shop"])
        ordering = filters.get("ordering")
        if filters.get("low_stock"):
            inventories = inventories.filter(variant__is_active=True, available_quantity__lte=F("low_stock_threshold"))
            ordering = ordering or LOW_STOCK_ORDERING
        return apply_ordering(inventories, ORDERINGS, ordering)
