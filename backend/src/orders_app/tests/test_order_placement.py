from decimal import Decimal
from unittest import mock

from rest_framework import status

from src.cart_app.models import CartItem
from src.cart_app.tests.helpers import put_in_cart
from src.inventory_app.models import Inventory, StockMovement
from src.inventory_app.tests.helpers import create_stocked_product, stock_of
from src.orders_app.models import Order, OrderItem, OrderStatus, OrderStatusHistory
from src.orders_app.tests.helpers import ORDERS_URL, OrderApiTestCase
from src.products_app.models import Product
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status

HAS_STOCK = "src.inventory_app.services.order_stock_service.OrderStockService.has_sufficient_stock"


class OrderPlacementTests(OrderApiTestCase):

    def submit(self, **overrides):
        return self.client.post(ORDERS_URL, {"address_id": self.address.id, **overrides}, format="json")

    def fill_cart(self):
        put_in_cart(self.customer, self.saree, 2)
        put_in_cart(self.customer, self.dupatta, 1)

    def assert_nothing_ordered(self, saree_stock=10, dupatta_stock=3, cart_items=2):
        self.assertFalse(Order.objects.exists())
        self.assertFalse(OrderItem.objects.exists())
        self.assertEqual(stock_of(self.saree), saree_stock)
        self.assertEqual(stock_of(self.dupatta), dupatta_stock)
        self.assertEqual(CartItem.objects.filter(cart__customer=self.customer).count(), cart_items)
        self.assertFalse(StockMovement.objects.filter(movement_type=StockMovement.Type.ORDER_DEDUCTION).exists())

    def test_customer_places_order_with_backend_totals(self):
        self.fill_cart()

        response = self.submit(customer_notes="Leave at the door.")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order_data = response.data["data"]["order"]
        self.assertRegex(order_data["order_number"], r"^ORD-\d{8}-[0-9A-F]{10}$")
        self.assertEqual(order_data["status"], OrderStatus.PENDING)
        self.assertEqual(order_data["subtotal"], "3450.50")
        self.assertEqual(order_data["discount_amount"], "600.02")
        self.assertEqual(order_data["delivery_charge"], "0.00")
        self.assertEqual(order_data["total_amount"], "2850.48")
        self.assertEqual(order_data["item_count"], 3)
        self.assertEqual(order_data["customer_notes"], "Leave at the door.")
        self.assertEqual(order_data["delivery_address"]["full_name"], self.address.full_name)
        self.assertEqual(order_data["delivery_address"]["postal_code"], self.address.postal_code)

    def test_multi_shop_cart_creates_one_order_grouped_by_shop(self):
        stole = create_stocked_product(self.shop, self.category, sku="STOLE-1", quantity=5, price=Decimal("300.00"))
        put_in_cart(self.customer, self.saree, 1)
        put_in_cart(self.customer, self.dupatta, 1)
        put_in_cart(self.customer, stole, 2)

        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.get()
        self.assertEqual(order.items.count(), 3)
        groups = {group["id"]: group for group in response.data["data"]["order"]["shops"]}
        self.assertEqual(set(groups), {self.shop.id, self.other_shop.id})
        self.assertEqual({item["product_id"] for item in groups[self.shop.id]["items"]}, {self.saree.id, stole.id})
        self.assertEqual([item["product_id"] for item in groups[self.other_shop.id]["items"]], [self.dupatta.id])
        self.assertEqual(groups[self.other_shop.id]["name"], self.other_shop.name)

    def test_order_items_keep_snapshot_after_product_changes(self):
        self.fill_cart()
        order_id = self.submit().data["data"]["order"]["id"]

        Product.objects.filter(pk=self.saree.pk).update(name="Renamed", price=Decimal("9999.00"), discount_price=None)

        item = OrderItem.objects.get(order_id=order_id, product=self.saree)
        self.assertEqual(item.product_name, "Product SAREE-1")
        self.assertEqual(item.product_sku, "SAREE-1")
        self.assertEqual(item.unit_price, Decimal("1500.00"))
        self.assertEqual(item.discount_amount, Decimal("600.02"))
        self.assertEqual(item.item_total, Decimal("2399.98"))
        self.assertEqual(item.shop_name, self.shop.name)

    def test_client_cannot_submit_prices_or_totals(self):
        self.fill_cart()

        response = self.submit(total_amount="1.00", customer_id=self.other_customer.id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("total_amount", response.data["errors"])
        self.assert_nothing_ordered()

    def test_stock_is_deducted_with_movements(self):
        self.fill_cart()

        order_id = self.submit().data["data"]["order"]["id"]

        self.assertEqual(stock_of(self.saree), 8)
        self.assertEqual(stock_of(self.dupatta), 2)
        for item in OrderItem.objects.filter(order_id=order_id):
            movement = StockMovement.objects.get(reference=item.stock_reference)
            self.assertEqual(movement.movement_type, StockMovement.Type.ORDER_DEDUCTION)
            self.assertEqual(movement.quantity, item.quantity)
            self.assertEqual(movement.performed_by, self.customer)

    def test_cart_is_cleared_and_history_recorded(self):
        self.fill_cart()

        order_id = self.submit().data["data"]["order"]["id"]

        self.assertFalse(CartItem.objects.filter(cart__customer=self.customer).exists())
        history = OrderStatusHistory.objects.get(order_id=order_id)
        self.assertEqual((history.previous_status, history.new_status), ("", OrderStatus.PENDING))
        self.assertEqual(history.changed_by, self.customer)

    def test_order_numbers_are_unique(self):
        put_in_cart(self.customer, self.saree, 1)
        first = self.submit().data["data"]["order"]["order_number"]
        put_in_cart(self.customer, self.saree, 1)
        second = self.submit().data["data"]["order"]["order_number"]

        self.assertNotEqual(first, second)

    def test_empty_cart_is_rejected(self):
        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Order.objects.exists())

    def test_unknown_address_is_rejected(self):
        self.fill_cart()

        response = self.submit(address_id=999999)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assert_nothing_ordered()

    def test_another_customers_address_is_rejected(self):
        self.fill_cart()

        response = self.submit(address_id=self.other_address.id)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assert_nothing_ordered()

    def test_inactive_product_is_rejected(self):
        self.fill_cart()
        Product.objects.filter(pk=self.dupatta.pk).update(is_active=False)

        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assert_nothing_ordered()

    def test_product_from_unapproved_shop_is_rejected(self):
        self.fill_cart()
        set_status(self.other_shop, Shop.ApprovalStatus.SUSPENDED)

        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assert_nothing_ordered()

    def test_insufficient_stock_rejects_whole_order(self):
        self.fill_cart()
        Inventory.objects.filter(product=self.dupatta).update(available_quantity=0)

        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assert_nothing_ordered(dupatta_stock=0)

    def test_stock_is_revalidated_during_order_creation(self):
        self.fill_cart()
        Inventory.objects.filter(product=self.dupatta).update(available_quantity=0)

        with mock.patch(HAS_STOCK, return_value=True):
            response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertLess(self.saree.id, self.dupatta.id)
        self.assert_nothing_ordered(dupatta_stock=0)

    def test_rejects_invalid_address_id(self):
        self.fill_cart()

        response = self.submit(address_id="abc")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_customers_can_place_orders(self):
        self.authenticate(self.seller)

        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_requires_authentication(self):
        self.client.credentials()

        response = self.submit()

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
