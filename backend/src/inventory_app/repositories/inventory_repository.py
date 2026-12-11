from django.db.models import F, Q
from django.utils import timezone

from src.common.ordering import apply_ordering
from src.inventory_app.models import Inventory
from src.products_app.repositories.category_repository import CategoryRepository

ORDERINGS = {
    "newest": ("-product__created_at", "-product_id"),
    "oldest": ("product__created_at", "product_id"),
    "name": ("product__name", "product_id"),
    "-name": ("-product__name", "-product_id"),
    "quantity": ("available_quantity", "product_id"),
    "-quantity": ("-available_quantity", "-product_id"),
}
LOW_STOCK_ORDERING = "quantity"


class InventoryRepository:

    @staticmethod
    def create(product_id, available_quantity=0):
        return Inventory.objects.create(product_id=product_id, available_quantity=available_quantity)

    @classmethod
    def get_by_product(cls, product_id):
        return cls._base_queryset().filter(product_id=product_id).first()

    @staticmethod
    def get_for_update(product_id):
        return Inventory.objects.select_for_update().filter(product_id=product_id).first()

    @staticmethod
    def lock_many(product_ids):
        return list(
            Inventory.objects.select_for_update()
            .filter(product_id__in=product_ids)
            .order_by("product_id")
        )

    @staticmethod
    def compare_and_set_quantity(inventory_id, expected_quantity, new_quantity):
        updated_rows = Inventory.objects.filter(
            pk=inventory_id,
            available_quantity=expected_quantity,
        ).update(available_quantity=new_quantity, updated_at=timezone.now())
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
    def available_quantities(product_ids):
        return dict(
            Inventory.objects.filter(product_id__in=product_ids).values_list("product_id", "available_quantity")
        )

    @classmethod
    def list_for_shop(cls, shop_id, filters):
        return cls._filtered(cls._base_queryset().filter(product__shop_id=shop_id), filters)

    @classmethod
    def list_all(cls, filters):
        return cls._filtered(cls._base_queryset(), filters)

    @staticmethod
    def _base_queryset():
        return Inventory.objects.select_related("product", "product__shop", "product__category")

    @staticmethod
    def _filtered(inventories, filters):
        inventories = inventories.filter(product__archived_at__isnull=True)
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
            inventories = inventories.filter(available_quantity__lte=F("low_stock_threshold"))
            ordering = ordering or LOW_STOCK_ORDERING
        return apply_ordering(inventories, ORDERINGS, ordering)
