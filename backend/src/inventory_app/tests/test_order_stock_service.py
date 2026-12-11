from unittest import mock

from django.db import IntegrityError, transaction
from django.test import TestCase

from src.inventory_app.exceptions import (
    InsufficientStock,
    InvalidOrderItems,
    InvalidOrderReference,
    InventoryNotFound,
    OrderDeductionNotFound,
    StockChangedConcurrently,
)
from src.inventory_app.models import Inventory, MovementType, StockMovement
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.inventory_app.repositories.stock_movement_repository import StockMovementRepository
from src.inventory_app.services.inventory_service import InventoryService
from src.inventory_app.services.order_stock_service import OrderStockService
from src.inventory_app.services.stock_ledger import StockLedger
from src.inventory_app.tests.helpers import create_stocked_product, stock_of
from src.products_app.tests.helpers import create_category, create_product, default_variant
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, create_shop
from src.users_app.tests.helpers import create_user


class OrderStockServiceTests(TestCase):

    def setUp(self):
        self.seller = create_seller()
        self.customer = create_user(email="customer@example.com")
        self.shop = create_shop(self.seller, Shop.ApprovalStatus.APPROVED)
        category = create_category()
        self.saree = create_stocked_product(self.shop, category, sku="A-1", quantity=10)
        self.kurta = create_stocked_product(self.shop, category, sku="B-1", quantity=1)
        self.unstocked = create_product(self.shop, category, sku="C-1")
        self.saree_variant_id = default_variant(self.saree).id
        self.kurta_variant_id = default_variant(self.kurta).id
        self.unstocked_variant_id = default_variant(self.unstocked).id
        self.service = OrderStockService()

    def test_has_sufficient_stock(self):
        self.assertTrue(self.service.has_sufficient_stock({self.saree_variant_id: 10, self.kurta_variant_id: 1}))
        self.assertFalse(self.service.has_sufficient_stock({self.saree_variant_id: 11}))
        self.assertFalse(self.service.has_sufficient_stock({self.unstocked_variant_id: 1}))

    def test_deduction_reduces_stock_and_records_movements(self):
        movements = self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 3, self.kurta_variant_id: 1}, self.customer)

        self.assertEqual((stock_of(self.saree), stock_of(self.kurta)), (7, 0))
        self.assertEqual(len(movements), 2)
        self.assertTrue(all(m.movement_type == MovementType.ORDER_DEDUCTION for m in movements))
        self.assertTrue(all(m.reference == "ORD-1" and m.performed_by == self.customer for m in movements))

    def test_items_as_pairs_are_merged(self):
        self.service.deduct_for_order("ORD-1", [(self.saree_variant_id, 2), (self.saree_variant_id, 3)])

        self.assertEqual(stock_of(self.saree), 5)
        self.assertEqual(StockMovement.objects.get().quantity, 5)

    def test_insufficient_stock_rejects_whole_order(self):
        with self.assertRaises(InsufficientStock) as context:
            self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 2, self.kurta_variant_id: 2})

        self.assertIn(str(self.kurta_variant_id), context.exception.errors["items"])
        self.assertEqual((stock_of(self.saree), stock_of(self.kurta)), (10, 1))
        self.assertFalse(StockMovement.objects.exists())

    def test_last_unit_can_only_be_sold_once(self):
        self.service.deduct_for_order("ORD-1", {self.kurta_variant_id: 1})

        with self.assertRaises(InsufficientStock):
            self.service.deduct_for_order("ORD-2", {self.kurta_variant_id: 1})

        self.assertEqual(stock_of(self.kurta), 0)
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_duplicate_deduction_is_ignored(self):
        first = self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 4})
        second = self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 4})

        self.assertEqual(stock_of(self.saree), 6)
        self.assertEqual([m.id for m in first], [m.id for m in second])
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_concurrent_duplicate_deduction_is_caught_by_unique_constraint(self):
        self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 2})
        real_lookup = StockMovementRepository.list_for_reference
        calls = []

        def stale_first_lookup(reference, movement_type):
            calls.append(reference)
            return [] if len(calls) == 1 else real_lookup(reference, movement_type)

        with mock.patch.object(StockMovementRepository, "list_for_reference", side_effect=stale_first_lookup):
            movements = self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 2})

        self.assertEqual(stock_of(self.saree), 8)
        self.assertEqual(len(movements), 1)
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_restoration_returns_deducted_stock_once(self):
        self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 3, self.kurta_variant_id: 1})

        first = self.service.restore_for_order("ORD-1")
        second = self.service.restore_for_order("ORD-1")

        self.assertEqual((stock_of(self.saree), stock_of(self.kurta)), (10, 1))
        self.assertEqual(len(first), 2)
        self.assertEqual([m.id for m in first], [m.id for m in second])
        self.assertEqual(StockMovement.objects.filter(movement_type=MovementType.ORDER_RESTORATION).count(), 2)

    def test_restoration_without_deduction_is_rejected(self):
        with self.assertRaises(OrderDeductionNotFound):
            self.service.restore_for_order("ORD-404")

    def test_restoration_restores_after_other_stock_changes(self):
        self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 3})
        InventoryService().admin_adjust(self.seller, self.saree.id, 2, "Count")

        movement = self.service.restore_for_order("ORD-1")[0]

        self.assertEqual((movement.previous_quantity, movement.new_quantity), (2, 5))

    def test_invalid_items_and_references_are_rejected(self):
        invalid_items = ({}, None, {self.saree_variant_id: 0}, {self.saree_variant_id: -1}, {self.saree_variant_id: 1.5}, {"abc": 1})
        for items in invalid_items:
            with self.subTest(items=items), self.assertRaises(InvalidOrderItems):
                self.service.deduct_for_order("ORD-1", items)
        for reference in ("", "   ", None, "x" * 65):
            with self.subTest(reference=reference), self.assertRaises(InvalidOrderReference):
                self.service.deduct_for_order(reference, {self.saree_variant_id: 1})

    def test_unknown_product_is_rejected(self):
        with self.assertRaises(InventoryNotFound):
            self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 1, self.unstocked_variant_id: 1})

        self.assertEqual(stock_of(self.saree), 10)

    def test_failure_mid_order_rolls_back_earlier_items(self):
        real_record = StockLedger.record
        calls = []

        def fail_on_second_item(ledger, *args, **kwargs):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError("database failure")
            return real_record(ledger, *args, **kwargs)

        with mock.patch.object(StockLedger, "record", autospec=True, side_effect=fail_on_second_item):
            with self.assertRaises(RuntimeError):
                self.service.deduct_for_order("ORD-1", {self.saree_variant_id: 2, self.kurta_variant_id: 1})

        self.assertEqual((stock_of(self.saree), stock_of(self.kurta)), (10, 1))
        self.assertFalse(StockMovement.objects.exists())

    def test_stale_read_is_rejected_instead_of_overwriting(self):
        real_get = InventoryRepository.get_for_update

        def concurrent_writer(product_id):
            inventory = real_get(product_id)
            Inventory.objects.filter(pk=inventory.pk).update(available_quantity=1)
            return inventory

        with mock.patch.object(InventoryRepository, "get_for_update", side_effect=concurrent_writer):
            with self.assertRaises(StockChangedConcurrently):
                InventoryService().admin_adjust(self.seller, self.saree.id, 8, "Count")

        self.assertNotEqual(stock_of(self.saree), 8)
        self.assertFalse(StockMovement.objects.exists())


class InventoryDatabaseConstraintTests(TestCase):

    def setUp(self):
        shop = create_shop(create_seller(), Shop.ApprovalStatus.APPROVED)
        self.product = create_stocked_product(shop, create_category(), quantity=5)
        self.inventory = Inventory.objects.get(product=self.product)

    def assert_integrity_error(self, create_row):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_row()

    def test_negative_stock_is_rejected_by_database(self):
        self.assert_integrity_error(lambda: Inventory.objects.filter(pk=self.inventory.pk).update(available_quantity=-1))

    def test_inconsistent_or_duplicate_movements_are_rejected_by_database(self):
        base = {"inventory": self.inventory, "previous_quantity": 5, "new_quantity": 3, "quantity": 2}
        StockMovement.objects.create(movement_type=MovementType.ORDER_DEDUCTION, reference="ORD-1", **base)
        invalid_rows = (
            {**base, "movement_type": MovementType.STOCK_OUT, "new_quantity": 4},
            {**base, "movement_type": MovementType.STOCK_OUT, "quantity": 0, "new_quantity": 5},
            {**base, "movement_type": MovementType.ORDER_DEDUCTION, "reference": ""},
            {**base, "movement_type": MovementType.ORDER_DEDUCTION, "reference": "ORD-1"},
            {**base, "movement_type": "THEFT"},
        )
        for fields in invalid_rows:
            with self.subTest(fields=fields):
                self.assert_integrity_error(lambda fields=fields: StockMovement.objects.create(**fields))
