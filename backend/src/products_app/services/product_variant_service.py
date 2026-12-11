from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from src.inventory_app.models import MovementType
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.services.inventory_initializer import InventoryInitializer
from src.inventory_app.services.stock_ledger import StockLedger
from src.products_app.exceptions import (
    DuplicateVariant,
    InconsistentVariants,
    VariantLimitReached,
    VariantNotFound,
    VariantRequired,
    VariantUnavailable,
)
from src.products_app.repositories.product_variant_repository import ProductVariantRepository

MAX_VARIANTS_PER_PRODUCT = 100
REPLACED_STOCK_REASON = "Stock is now kept per size and colour"


class ProductVariantService:
    """Keeps the hidden default variant active only while a product has no active size or colour."""

    def __init__(
        self,
        variant_repository=ProductVariantRepository,
        inventory_repository=InventoryRepository,
        inventory_initializer=None,
        ledger=None,
    ):
        self._variant_repository = variant_repository
        self._inventory_repository = inventory_repository
        self._inventory_initializer = inventory_initializer or InventoryInitializer()
        self._ledger = ledger or StockLedger()

    @staticmethod
    def choose(product, variant_id=None):
        active_variants = [variant for variant in product.variants.all() if variant.is_active]
        if variant_id is not None:
            variant = next((variant for variant in active_variants if variant.id == variant_id), None)
            if variant is None:
                raise VariantUnavailable()
            return variant
        if len(active_variants) != 1:
            raise VariantRequired()
        return active_variants[0]

    def create_default(self, product_id, initial_quantity, performed_by):
        variant = self._variant_repository.create(product_id)
        self._inventory_initializer.initialize(variant, initial_quantity, performed_by)

    @transaction.atomic
    def add(self, product_id, options, performed_by):
        existing = {(variant.size, variant.color): variant for variant in self._variant_repository.list_for_product(product_id)}
        requested = [(option["size"], option["color"]) for option in options]
        if len(set(requested)) != len(requested):
            raise DuplicateVariant()
        if len(existing.keys() | set(requested)) - 1 > MAX_VARIANTS_PER_PRODUCT:
            raise VariantLimitReached()
        for option in options:
            variant = existing.get((option["size"], option["color"]))
            if variant is None:
                variant = self._variant_repository.create(product_id, option["size"], option["color"])
                self._inventory_initializer.initialize(variant, option["initial_quantity"], performed_by)
            elif variant.is_active:
                raise DuplicateVariant()
            else:
                self._variant_repository.set_active(variant, True)
                self._add_stock(variant, option["initial_quantity"], performed_by)
        self._sync_default(product_id, performed_by)

    @transaction.atomic
    def set_active(self, product_id, variant_id, is_active, performed_by):
        self._variant_repository.set_active(self._get_option(product_id, variant_id), is_active)
        self._sync_default(product_id, performed_by)

    @transaction.atomic
    def remove(self, product_id, variant_id, performed_by):
        variant = self._get_option(product_id, variant_id)
        try:
            with transaction.atomic():
                self._inventory_repository.delete_for_variant(variant.id)
                self._variant_repository.delete(variant)
            is_deleted = True
        except (ProtectedError, IntegrityError):
            self._variant_repository.set_active(variant, False)
            is_deleted = False
        self._sync_default(product_id, performed_by)
        return is_deleted

    def _get_option(self, product_id, variant_id):
        variant = self._variant_repository.get_for_product(variant_id, product_id)
        if variant is None or variant.is_default:
            raise VariantNotFound()
        return variant

    def _add_stock(self, variant, quantity, performed_by):
        if quantity:
            self._ledger.change_stock(
                variant.id,
                MovementType.STOCK_IN,
                lambda current: current + quantity,
                performed_by,
            )

    def _sync_default(self, product_id, performed_by):
        variants = self._variant_repository.list_for_product(product_id)
        active_options = [variant for variant in variants if variant.is_active and not variant.is_default]
        self._ensure_consistent(active_options)
        default = next(variant for variant in variants if variant.is_default)
        if default.is_active != (not active_options):
            self._variant_repository.set_active(default, not active_options)
        if active_options and default.inventory.available_quantity:
            self._ledger.change_stock(
                default.id,
                MovementType.ADJUSTMENT,
                lambda current: 0,
                performed_by,
                REPLACED_STOCK_REASON,
            )

    @staticmethod
    def _ensure_consistent(options):
        if len({(bool(option.size), bool(option.color)) for option in options}) > 1:
            raise InconsistentVariants()
