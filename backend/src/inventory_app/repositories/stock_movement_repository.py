from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.inventory_app.models import StockMovement


class StockMovementRepository:

    @staticmethod
    def create(**fields):
        return StockMovement.objects.create(**fields)

    @staticmethod
    def list_for_reference(reference, movement_type):
        return list(
            StockMovement.objects.filter(reference=reference, movement_type=movement_type)
            .select_related("inventory")
            .order_by("inventory__product_id")
        )

    @classmethod
    def list_for_inventory(cls, inventory_id, filters):
        return cls._filtered(cls._base_queryset().filter(inventory_id=inventory_id), filters)

    @classmethod
    def list_all(cls, filters):
        return cls._filtered(cls._base_queryset(), filters)

    @staticmethod
    def _base_queryset():
        return StockMovement.objects.select_related(
            "inventory",
            "inventory__product",
            "inventory__product__shop",
            "performed_by",
        )

    @staticmethod
    def _filtered(movements, filters):
        if filters.get("movement_type"):
            movements = movements.filter(movement_type=filters["movement_type"])
        if filters.get("date_from"):
            movements = movements.filter(created_at__date__gte=filters["date_from"])
        if filters.get("date_to"):
            movements = movements.filter(created_at__date__lte=filters["date_to"])
        if filters.get("product") is not None:
            movements = movements.filter(inventory__product_id=filters["product"])
        if filters.get("shop") is not None:
            movements = movements.filter(inventory__product__shop_id=filters["shop"])
        if filters.get("reference"):
            movements = movements.filter(reference=filters["reference"])
        return apply_ordering(movements, DATE_ORDERINGS, filters.get("ordering"))
