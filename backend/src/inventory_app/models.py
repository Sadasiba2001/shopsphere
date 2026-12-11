from django.conf import settings
from django.db import models
from django.db.models import F, Q

from src.products_app.models import Product, ProductVariant

DEFAULT_LOW_STOCK_THRESHOLD = 5
MAX_STOCK_QUANTITY = 1_000_000


class MovementType(models.TextChoices):
    STOCK_IN = "STOCK_IN", "Stock in"
    STOCK_OUT = "STOCK_OUT", "Stock out"
    ADJUSTMENT = "ADJUSTMENT", "Adjustment"
    ORDER_DEDUCTION = "ORDER_DEDUCTION", "Order deduction"
    ORDER_RESTORATION = "ORDER_RESTORATION", "Order restoration"


ORDER_MOVEMENT_TYPES = (MovementType.ORDER_DEDUCTION, MovementType.ORDER_RESTORATION)


class Inventory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="inventories")
    variant = models.OneToOneField(ProductVariant, on_delete=models.PROTECT, related_name="inventory")
    available_quantity = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=DEFAULT_LOW_STOCK_THRESHOLD)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "inventories"
        constraints = [
            models.CheckConstraint(
                condition=Q(available_quantity__gte=0),
                name="inventory_available_non_negative",
            ),
        ]

    def __str__(self):
        return f"Inventory of variant {self.variant_id}"


class StockMovement(models.Model):

    Type = MovementType

    inventory = models.ForeignKey(Inventory, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = models.PositiveIntegerField()
    previous_quantity = models.PositiveIntegerField()
    new_quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=255, blank=True)
    reference = models.CharField(max_length=64, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(movement_type__in=MovementType.values),
                name="stock_movement_type_valid",
            ),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="stock_movement_quantity_positive"),
            models.CheckConstraint(
                condition=Q(new_quantity=F("previous_quantity") + F("quantity"))
                | Q(new_quantity=F("previous_quantity") - F("quantity")),
                name="stock_movement_quantities_consistent",
            ),
            models.CheckConstraint(
                condition=~Q(movement_type__in=ORDER_MOVEMENT_TYPES) | ~Q(reference=""),
                name="stock_movement_order_requires_reference",
            ),
            models.UniqueConstraint(
                fields=["inventory", "movement_type", "reference"],
                condition=Q(movement_type__in=ORDER_MOVEMENT_TYPES),
                name="stock_movement_order_once_per_reference",
            ),
        ]
        indexes = [
            models.Index(fields=["inventory", "-created_at"], name="stock_move_inventory_idx"),
            models.Index(fields=["movement_type", "-created_at"], name="stock_move_type_created_idx"),
            models.Index(fields=["reference"], name="stock_move_reference_idx"),
        ]

    def __str__(self):
        return f"{self.movement_type} {self.quantity} on inventory {self.inventory_id}"
