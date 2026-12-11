from django.urls import reverse

from src.inventory_app.models import Inventory
from src.products_app.tests.helpers import ProductApiTestCase, create_product, default_variant

MY_INVENTORY_URL = reverse("inventory:my-list")
MY_LOW_STOCK_URL = reverse("inventory:my-low-stock")
ADMIN_INVENTORY_URL = reverse("inventory:admin-list")
ADMIN_LOW_STOCK_URL = reverse("inventory:admin-low-stock")
ADMIN_MOVEMENTS_URL = reverse("inventory:admin-movements")


def my_inventory_url(product_id, action=None):
    name = "inventory:my-detail" if action is None else f"inventory:my-{action}"
    return reverse(name, args=[product_id])


def admin_inventory_url(product_id, action=None):
    name = "inventory:admin-detail" if action is None else f"inventory:admin-{action}"
    return reverse(name, args=[product_id])


def create_stocked_product(shop, category, sku="SKU-1", quantity=0, low_stock_threshold=5, **overrides):
    product = create_product(shop, category, sku=sku, **overrides)
    Inventory.objects.create(
        product=product,
        variant=default_variant(product),
        available_quantity=quantity,
        low_stock_threshold=low_stock_threshold,
    )
    return product


def stock_of(product):
    return Inventory.objects.get(product=product).available_quantity


class InventoryApiTestCase(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_stocked_product(self.shop, self.category, sku="S-1", quantity=20)
        self.other_product = create_stocked_product(self.other_shop, self.category, sku="O-1", quantity=7)
