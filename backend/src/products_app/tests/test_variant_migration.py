from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

BEFORE_OPTIONS = [
    ("products_app", "0005_product_category_optional"),
    ("inventory_app", "0001_initial"),
    ("cart_app", "0001_initial"),
    ("orders_app", "0003_order_coupon"),
]


class VariantMigrationTests(TransactionTestCase):

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def setUp(self):
        latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(self.migrate, latest)
        self.latest = latest
        changed_apps = {app_label for app_label, _ in BEFORE_OPTIONS}
        self.old_apps = self.migrate([*BEFORE_OPTIONS, *(node for node in latest if node[0] not in changed_apps)])

    def test_existing_stock_carts_and_orders_move_to_a_default_option(self):
        get_model = self.old_apps.get_model
        owner = get_model("users_app", "User").objects.create(email="owner@example.com", password="x")
        shop = get_model("shops_app", "Shop").objects.create(owner=owner, name="Shop", slug="shop")
        products = [
            get_model("products_app", "Product").objects.create(
                shop=shop, name=sku, slug=sku.lower(), sku=sku, price=100
            )
            for sku in ("NO-STOCK-ROW", "STOCKED")
        ]
        stocked = products[1]
        inventory = get_model("inventory_app", "Inventory").objects.create(product=stocked, available_quantity=7)
        movement = get_model("inventory_app", "StockMovement").objects.create(
            inventory=inventory, movement_type="STOCK_IN", quantity=7, previous_quantity=0, new_quantity=7
        )
        cart = get_model("cart_app", "Cart").objects.create(customer=owner)
        cart_item = get_model("cart_app", "CartItem").objects.create(cart=cart, product=stocked, quantity=2)
        order = get_model("orders_app", "Order").objects.create(
            customer=owner, order_number="ORD-1", subtotal=100, total_amount=100, delivery_address={}
        )
        order_item = get_model("orders_app", "OrderItem").objects.create(
            order=order, product=stocked, shop=shop, product_name="S", product_sku="S", unit_price=100, quantity=1, item_total=100
        )

        new_apps = self.migrate(self.latest)

        variants = new_apps.get_model("products_app", "ProductVariant").objects
        self.assertEqual(variants.count(), 2)
        variant = variants.get(product_id=stocked.id)
        self.assertEqual((variant.size, variant.color, variant.is_active), ("", "", True))
        Inventory = new_apps.get_model("inventory_app", "Inventory")
        moved_inventory = Inventory.objects.get(pk=inventory.id)
        self.assertEqual((moved_inventory.variant_id, moved_inventory.available_quantity), (variant.id, 7))
        self.assertEqual(new_apps.get_model("inventory_app", "StockMovement").objects.get(pk=movement.id).inventory_id, inventory.id)
        self.assertEqual(Inventory.objects.get(product_id=products[0].id).available_quantity, 0)
        self.assertEqual(new_apps.get_model("cart_app", "CartItem").objects.get(pk=cart_item.id).variant_id, variant.id)
        self.assertEqual(new_apps.get_model("orders_app", "OrderItem").objects.get(pk=order_item.id).variant_id, variant.id)
