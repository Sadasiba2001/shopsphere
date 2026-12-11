from src.inventory_app.exceptions import InventoryNotFound
from src.inventory_app.models import MovementType
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.repositories.stock_movement_repository import StockMovementRepository
from src.inventory_app.services.stock_ledger import StockLedger
from src.products_app.exceptions import VariantRequired
from src.products_app.services.product_service import ProductService
from src.shops_app.services.shop_service import ShopService


class InventoryService:

    def __init__(
        self,
        inventory_repository=InventoryRepository,
        movement_repository=StockMovementRepository,
        ledger=None,
        product_service=None,
        shop_service=None,
    ):
        self._inventory_repository = inventory_repository
        self._movement_repository = movement_repository
        self._ledger = ledger or StockLedger()
        self._product_service = product_service or ProductService()
        self._shop_service = shop_service or ShopService()

    def list_my_inventory(self, owner, filters):
        shop = self._shop_service.get_my_shop(owner)
        return self._inventory_repository.list_for_shop(shop.id, filters)

    def get_my_inventory(self, owner, product_id, variant_id=None):
        product = self._product_service.get_my_product(owner, product_id)
        return self.get_inventory(product.id, variant_id)

    def list_my_movements(self, owner, product_id, filters, variant_id=None):
        product = self._product_service.get_my_product(owner, product_id)
        return self.list_product_movements(product.id, filters, variant_id)

    def stock_in(self, owner, product_id, quantity, reason="", reference="", variant_id=None):
        inventory = self._get_my_manageable_inventory(owner, product_id, variant_id)
        return self._change(inventory, MovementType.STOCK_IN, lambda current: current + quantity, owner, reason, reference)

    def stock_out(self, owner, product_id, quantity, reason, reference="", variant_id=None):
        inventory = self._get_my_manageable_inventory(owner, product_id, variant_id)
        return self._change(inventory, MovementType.STOCK_OUT, lambda current: current - quantity, owner, reason, reference)

    def adjust(self, owner, product_id, new_quantity, reason, variant_id=None):
        inventory = self._get_my_manageable_inventory(owner, product_id, variant_id)
        return self._change(inventory, MovementType.ADJUSTMENT, lambda current: new_quantity, owner, reason)

    def update_low_stock_threshold(self, owner, product_id, low_stock_threshold, variant_id=None):
        inventory = self._get_my_manageable_inventory(owner, product_id, variant_id)
        return self._inventory_repository.update_threshold(inventory, low_stock_threshold)

    def list_inventory(self, filters):
        return self._inventory_repository.list_all(filters)

    def get_inventory(self, product_id, variant_id=None):
        if variant_id is not None:
            inventory = self._inventory_repository.get_by_variant(product_id, variant_id)
            if inventory is None:
                raise InventoryNotFound()
            return inventory
        inventories = self._inventory_repository.list_active_for_product(product_id)
        if not inventories:
            raise InventoryNotFound()
        if len(inventories) > 1:
            raise VariantRequired()
        return inventories[0]

    def list_movements(self, filters):
        return self._movement_repository.list_all(filters)

    def list_product_movements(self, product_id, filters, variant_id=None):
        if not self._inventory_repository.exists_for_product(product_id):
            raise InventoryNotFound()
        return self._movement_repository.list_all({**filters, "product": product_id, "variant": variant_id})

    def admin_adjust(self, admin, product_id, new_quantity, reason, variant_id=None):
        inventory = self.get_inventory(product_id, variant_id)
        return self._change(inventory, MovementType.ADJUSTMENT, lambda current: new_quantity, admin, reason)

    def _get_my_manageable_inventory(self, owner, product_id, variant_id):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        return self.get_inventory(product.id, variant_id)

    def _change(self, inventory, movement_type, compute_new_quantity, performed_by, reason, reference=""):
        movement = self._ledger.change_stock(
            inventory.variant_id,
            movement_type,
            compute_new_quantity,
            performed_by,
            reason,
            reference,
        )
        return self.get_inventory(inventory.product_id, inventory.variant_id), movement
