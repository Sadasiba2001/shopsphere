from src.cart_app.models import CartItem
from src.cart_app.tests.helpers import CHECKOUT_PREVIEW_URL, CartApiTestCase, put_in_cart
from src.customers_app.models import Address
from src.customers_app.tests.helpers import create_address
from src.inventory_app.models import Inventory, StockMovement
from src.products_app.models import Product


class CheckoutPreviewTests(CartApiTestCase):

    def setUp(self):
        super().setUp()
        self.address = create_address(self.customer, is_default=True)
        self.other_address = create_address(self.other_customer, is_default=True)

    def preview(self, address_id=None):
        return self.client.post(
            CHECKOUT_PREVIEW_URL,
            {"address_id": address_id or self.address.id},
            format="json",
        )

    def test_returns_summary_with_address_items_and_totals(self):
        put_in_cart(self.customer, self.saree, 2)
        put_in_cart(self.customer, self.dupatta, 1)

        response = self.preview()

        self.assertEqual(response.status_code, 200)
        checkout = response.data["data"]["checkout"]
        self.assertEqual(checkout["address"]["id"], self.address.id)
        self.assertEqual(len(checkout["items"]), 2)
        self.assertEqual(checkout["items"][0]["unit_price"], "1199.99")
        self.assertEqual(checkout["items"][0]["item_total"], "2399.98")
        self.assertEqual(checkout["subtotal"], "3450.50")
        self.assertEqual(checkout["discount_total"], "600.02")
        self.assertEqual(checkout["total"], "2850.48")
        self.assertEqual(checkout["item_count"], 3)

    def test_uses_current_prices_not_prices_at_add_time(self):
        put_in_cart(self.customer, self.dupatta, 1)
        Product.objects.filter(pk=self.dupatta.pk).update(price="500.00")

        response = self.preview()

        self.assertEqual(response.data["data"]["checkout"]["total"], "500.00")

    def test_empty_cart_is_rejected(self):
        response = self.preview()

        self.assertEqual(response.status_code, 400)
        self.assertIn("cart", response.data["errors"])

    def test_missing_or_unknown_address_is_rejected(self):
        put_in_cart(self.customer, self.saree, 1)

        self.assertEqual(self.client.post(CHECKOUT_PREVIEW_URL, {}, format="json").status_code, 400)
        self.assertEqual(self.preview(999999).status_code, 404)

    def test_another_customers_address_is_rejected(self):
        put_in_cart(self.customer, self.saree, 1)

        response = self.preview(self.other_address.id)

        self.assertEqual(response.status_code, 404)

    def test_stock_is_revalidated(self):
        item = put_in_cart(self.customer, self.dupatta, 3)
        Inventory.objects.filter(product=self.dupatta).update(available_quantity=2)

        response = self.preview()

        self.assertEqual(response.status_code, 409)
        self.assertIn(str(item.id), response.data["errors"]["items"])

    def test_unavailable_product_is_rejected(self):
        item = put_in_cart(self.customer, self.saree, 1)
        Product.objects.filter(pk=self.saree.pk).update(is_active=False)

        response = self.preview()

        self.assertEqual(response.status_code, 409)
        self.assertIn(str(item.id), response.data["errors"]["items"])

    def test_preview_creates_nothing_and_deducts_nothing(self):
        put_in_cart(self.customer, self.saree, 2)
        movements_before = StockMovement.objects.count()

        response = self.preview()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, 10)
        self.assertEqual(StockMovement.objects.count(), movements_before)
        self.assertEqual(CartItem.objects.get(cart__customer=self.customer).quantity, 2)
        self.assertEqual(Address.objects.count(), 2)

    def test_only_customers_can_preview(self):
        self.authenticate(self.seller)
        self.assertEqual(self.preview().status_code, 403)
        self.client.credentials()
        self.assertEqual(self.preview().status_code, 401)
