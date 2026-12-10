from collections.abc import Mapping

from django.db import IntegrityError, transaction

from src.inventory_app.exceptions import (
    InsufficientStock,
    InvalidOrderItems,
    InvalidOrderReference,
    InventoryNotFound,
    OrderDeductionNotFound,
)
from src.inventory_app.models import MovementType
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.repositories.stock_movement_repository import StockMovementRepository
from src.inventory_app.services.stock_ledger import StockLedger

ORDER_DEDUCTION_REASON = "Order placed"
ORDER_RESTORATION_REASON = "Order cancelled"
ITEM_RETURNED_REASON = "Item returned"
MAX_REFERENCE_LENGTH = 64


class OrderStockService:

    def __init__(
        self,
        inventory_repository=InventoryRepository,
        movement_repository=StockMovementRepository,
        ledger=None,
    ):
        self._inventory_repository = inventory_repository
        self._movement_repository = movement_repository
        self._ledger = ledger or StockLedger()

    def has_sufficient_stock(self, items):
        requested = self._normalize_items(items)
        available = self._inventory_repository.available_quantities(list(requested))
        return all(available.get(product_id, 0) >= quantity for product_id, quantity in requested.items())

    def deduct_for_order(self, reference, items, performed_by=None):
        reference = self._normalize_reference(reference)
        requested = self._normalize_items(items)
        try:
            with transaction.atomic():
                inventories = self._lock_inventories(requested)
                existing = self._movement_repository.list_for_reference(reference, MovementType.ORDER_DEDUCTION)
                if existing:
                    return existing
                self._ensure_sufficient(inventories, requested)
                return [
                    self._ledger.record(
                        inventory,
                        MovementType.ORDER_DEDUCTION,
                        inventory.available_quantity - requested[inventory.product_id],
                        performed_by,
                        ORDER_DEDUCTION_REASON,
                        reference,
                    )
                    for inventory in inventories
                ]
        except IntegrityError as error:
            return self._existing_or_raise(reference, MovementType.ORDER_DEDUCTION, error)

    def restore_for_order(self, reference, performed_by=None, reason=ORDER_RESTORATION_REASON):
        reference = self._normalize_reference(reference)
        try:
            with transaction.atomic():
                deductions = self._movement_repository.list_for_reference(reference, MovementType.ORDER_DEDUCTION)
                if not deductions:
                    raise OrderDeductionNotFound()
                product_ids = [deduction.inventory.product_id for deduction in deductions]
                inventories = {inventory.id: inventory for inventory in self._inventory_repository.lock_many(product_ids)}
                existing = self._movement_repository.list_for_reference(reference, MovementType.ORDER_RESTORATION)
                if existing:
                    return existing
                return [
                    self._ledger.record(
                        inventories[deduction.inventory_id],
                        MovementType.ORDER_RESTORATION,
                        inventories[deduction.inventory_id].available_quantity + deduction.quantity,
                        performed_by,
                        reason,
                        reference,
                    )
                    for deduction in deductions
                ]
        except IntegrityError as error:
            return self._existing_or_raise(reference, MovementType.ORDER_RESTORATION, error)

    def _lock_inventories(self, requested):
        inventories = self._inventory_repository.lock_many(list(requested))
        if len(inventories) != len(requested):
            raise InventoryNotFound()
        return inventories

    @staticmethod
    def _ensure_sufficient(inventories, requested):
        short_products = [
            inventory.product_id
            for inventory in inventories
            if inventory.available_quantity < requested[inventory.product_id]
        ]
        if short_products:
            raise InsufficientStock(
                errors={"items": {str(product_id): ["Not enough stock available."] for product_id in short_products}}
            )

    def _existing_or_raise(self, reference, movement_type, error):
        existing = self._movement_repository.list_for_reference(reference, movement_type)
        if existing:
            return existing
        raise error

    @staticmethod
    def _normalize_reference(reference):
        reference = str(reference or "").strip()
        if not reference or len(reference) > MAX_REFERENCE_LENGTH:
            raise InvalidOrderReference()
        return reference

    @staticmethod
    def _normalize_items(items):
        pairs = items.items() if isinstance(items, Mapping) else (items or [])
        requested = {}
        for product_id, quantity in pairs:
            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                raise InvalidOrderItems()
            try:
                product_id = int(product_id)
            except (TypeError, ValueError) as error:
                raise InvalidOrderItems() from error
            requested[product_id] = requested.get(product_id, 0) + quantity
        if not requested:
            raise InvalidOrderItems()
        return requested
