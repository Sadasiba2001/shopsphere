from django.db import transaction

from src.inventory_app.exceptions import (
    InsufficientStock,
    InventoryNotFound,
    StockChangedConcurrently,
    StockUnchanged,
)
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.repositories.stock_movement_repository import StockMovementRepository


class StockLedger:

    def __init__(self, inventory_repository=InventoryRepository, movement_repository=StockMovementRepository):
        self._inventory_repository = inventory_repository
        self._movement_repository = movement_repository

    def change_stock(self, product_id, movement_type, compute_new_quantity, performed_by, reason="", reference=""):
        with transaction.atomic():
            inventory = self._inventory_repository.get_for_update(product_id)
            if inventory is None:
                raise InventoryNotFound()
            new_quantity = compute_new_quantity(inventory.available_quantity)
            return self.record(inventory, movement_type, new_quantity, performed_by, reason, reference)

    def record(self, locked_inventory, movement_type, new_quantity, performed_by, reason="", reference=""):
        previous_quantity = locked_inventory.available_quantity
        if new_quantity < 0:
            raise InsufficientStock()
        if new_quantity == previous_quantity:
            raise StockUnchanged()
        with transaction.atomic():
            changed = self._inventory_repository.compare_and_set_quantity(
                locked_inventory.id,
                previous_quantity,
                new_quantity,
            )
            if not changed:
                raise StockChangedConcurrently()
            locked_inventory.available_quantity = new_quantity
            return self._movement_repository.create(
                inventory=locked_inventory,
                movement_type=movement_type,
                quantity=abs(new_quantity - previous_quantity),
                previous_quantity=previous_quantity,
                new_quantity=new_quantity,
                reason=reason,
                reference=reference,
                performed_by=performed_by,
            )
