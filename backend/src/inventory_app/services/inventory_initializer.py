from src.inventory_app.models import MovementType
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.services.stock_ledger import StockLedger

INITIAL_STOCK_REASON = "Initial stock"


class InventoryInitializer:

    def __init__(self, inventory_repository=InventoryRepository, ledger=None):
        self._inventory_repository = inventory_repository
        self._ledger = ledger or StockLedger()

    def initialize(self, product_id, initial_quantity, performed_by):
        inventory = self._inventory_repository.create(product_id)
        if initial_quantity:
            self._ledger.record(inventory, MovementType.STOCK_IN, initial_quantity, performed_by, INITIAL_STOCK_REASON)
        return inventory
