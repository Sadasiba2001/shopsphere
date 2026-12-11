import threading

from django.db import connection
from django.test import TransactionTestCase

from src.inventory_app.models import MovementType, StockMovement
from src.inventory_app.services.order_stock_service import OrderStockService
from src.inventory_app.tests.helpers import create_stocked_product, stock_of
from src.products_app.tests.helpers import create_category, default_variant
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import create_seller, create_shop


class LastUnitRaceTests(TransactionTestCase):

    def setUp(self):
        shop = create_shop(create_seller(), Shop.ApprovalStatus.APPROVED)
        self.product = create_stocked_product(shop, create_category(), quantity=1)
        self.product_variant_id = default_variant(self.product).id

    def test_two_buyers_cannot_both_take_the_last_unit(self):
        barrier = threading.Barrier(2)
        outcomes = []

        def buy(reference):
            try:
                barrier.wait()
                OrderStockService().deduct_for_order(reference, {self.product_variant_id: 1})
                outcomes.append("sold")
            except Exception as error:
                outcomes.append(type(error).__name__)
            finally:
                connection.close()

        threads = [threading.Thread(target=buy, args=(f"ORD-{index}",)) for index in (1, 2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        deductions = StockMovement.objects.filter(movement_type=MovementType.ORDER_DEDUCTION).count()
        self.assertEqual(len(outcomes), 2)
        self.assertLessEqual(outcomes.count("sold"), 1)
        self.assertEqual(deductions, outcomes.count("sold"))
        self.assertEqual(stock_of(self.product), 1 - deductions)
