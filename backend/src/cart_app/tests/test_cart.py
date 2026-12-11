from src.cart_app.models import Cart, CartItem
from src.cart_app.tests.helpers import (
    CART_CLEAR_URL,
    CART_ITEMS_URL,
    CART_URL,
    CartApiTestCase,
    cart_item_url,
    put_in_cart,
)
from src.inventory_app.models import Inventory
from src.products_app.models import Product
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class CartReadTests(CartApiTestCase):

    def test_empty_cart_is_created_on_first_view(self):
        response = self.client.get(CART_URL)

        self.assertEqual(response.status_code, 200)
        cart = response.data["data"]["cart"]
        self.assertEqual(cart["items"], [])
        self.assertEqual(cart["total"], "0.00")
        self.assertEqual(Cart.objects.filter(customer=self.customer).count(), 1)

    def test_prices_and_totals_are_calculated_on_the_backend(self):
        put_in_cart(self.customer, self.saree, 3)
        put_in_cart(self.customer, self.dupatta, 2)

        cart = self.client.get(CART_URL).data["data"]["cart"]

        saree_line, dupatta_line = cart["items"]
        self.assertEqual(saree_line["original_unit_price"], "1500.00")
        self.assertEqual(saree_line["unit_price"], "1199.99")
        self.assertEqual(saree_line["discount"], "900.03")
        self.assertEqual(saree_line["item_total"], "3599.97")
        self.assertEqual(dupatta_line["item_total"], "901.00")
        self.assertEqual(cart["subtotal"], "5401.00")
        self.assertEqual(cart["discount_total"], "900.03")
        self.assertEqual(cart["total"], "4500.97")
        self.assertEqual(cart["item_count"], 5)
        self.assertFalse(cart["has_issues"])

    def test_cart_does_not_expose_stock_quantities(self):
        put_in_cart(self.customer, self.saree, 1)

        product = self.client.get(CART_URL).data["data"]["cart"]["items"][0]["product"]

        self.assertNotIn("available_quantity", product)
        self.assertTrue(product["in_stock"])
        self.assertEqual(product["shop"]["slug"], self.shop.slug)

    def test_unavailable_and_short_items_are_flagged_and_left_out_of_totals(self):
        put_in_cart(self.customer, self.saree, 1)
        put_in_cart(self.customer, self.dupatta, 2)
        Product.objects.filter(pk=self.saree.pk).update(is_active=False)
        Inventory.objects.filter(product=self.dupatta).update(available_quantity=1)

        cart = self.client.get(CART_URL).data["data"]["cart"]

        statuses = [line["status"] for line in cart["items"]]
        self.assertEqual(statuses, ["UNAVAILABLE", "INSUFFICIENT_STOCK"])
        self.assertTrue(all(line["problem"] for line in cart["items"]))
        self.assertTrue(cart["has_issues"])
        self.assertEqual(cart["total"], "0.00")

    def test_items_from_suspended_shops_are_unavailable(self):
        put_in_cart(self.customer, self.saree, 1)
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)

        cart = self.client.get(CART_URL).data["data"]["cart"]

        self.assertEqual(cart["items"][0]["status"], "UNAVAILABLE")


class CartAddTests(CartApiTestCase):

    def test_adds_product_with_default_quantity(self):
        response = self.client.post(CART_ITEMS_URL, {"product_id": self.saree.id}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(CartItem.objects.get(cart__customer=self.customer).quantity, 1)
        self.assertEqual(response.data["data"]["cart"]["total"], "1199.99")

    def test_adding_same_product_increases_quantity_without_duplicates(self):
        self.client.post(CART_ITEMS_URL, {"product_id": self.saree.id, "quantity": 2}, format="json")
        response = self.client.post(CART_ITEMS_URL, {"product_id": self.saree.id, "quantity": 3}, format="json")

        self.assertEqual(response.status_code, 200)
        items = CartItem.objects.filter(cart__customer=self.customer)
        self.assertEqual(items.count(), 1)
        self.assertEqual(items.get().quantity, 5)

    def test_invalid_quantities_are_rejected(self):
        for quantity in (0, -1, "two", 1_000_001):
            response = self.client.post(
                CART_ITEMS_URL,
                {"product_id": self.saree.id, "quantity": quantity},
                format="json",
            )
            self.assertEqual(response.status_code, 400, quantity)
        self.assertFalse(CartItem.objects.exists())

    def test_quantity_above_stock_is_rejected(self):
        response = self.client.post(CART_ITEMS_URL, {"product_id": self.dupatta.id, "quantity": 4}, format="json")

        self.assertEqual(response.status_code, 409)
        self.assertIn("quantity", response.data["errors"])
        self.assertFalse(CartItem.objects.exists())

    def test_combined_quantity_above_stock_is_rejected(self):
        put_in_cart(self.customer, self.dupatta, 2)

        response = self.client.post(CART_ITEMS_URL, {"product_id": self.dupatta.id, "quantity": 2}, format="json")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(CartItem.objects.get(cart__customer=self.customer).quantity, 2)

    def test_hidden_products_cannot_be_added(self):
        Product.objects.filter(pk=self.saree.pk).update(is_active=False)
        set_status(self.other_shop, Shop.ApprovalStatus.SUSPENDED)

        for product_id in (self.saree.id, self.dupatta.id, 999999):
            response = self.client.post(CART_ITEMS_URL, {"product_id": product_id}, format="json")
            self.assertEqual(response.status_code, 400, product_id)
            self.assertIn("product_id", response.data["errors"])
        self.assertFalse(CartItem.objects.exists())

    def test_client_prices_are_refused(self):
        response = self.client.post(
            CART_ITEMS_URL,
            {"product_id": self.saree.id, "quantity": 1, "unit_price": "1.00", "total": "1.00"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("unit_price", response.data["errors"])
        self.assertFalse(CartItem.objects.exists())


class CartUpdateRemoveTests(CartApiTestCase):

    def setUp(self):
        super().setUp()
        self.item = put_in_cart(self.customer, self.saree, 2)
        self.other_item = put_in_cart(self.other_customer, self.saree, 1)

    def test_updates_quantity(self):
        response = self.client.patch(cart_item_url(self.item.id), {"quantity": 4}, format="json")

        self.assertEqual(response.status_code, 200)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 4)
        self.assertEqual(response.data["data"]["cart"]["total"], "4799.96")

    def test_update_revalidates_stock_and_quantity(self):
        too_many = self.client.patch(cart_item_url(self.item.id), {"quantity": 11}, format="json")
        zero = self.client.patch(cart_item_url(self.item.id), {"quantity": 0}, format="json")

        self.assertEqual(too_many.status_code, 409)
        self.assertEqual(zero.status_code, 400)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 2)

    def test_update_rejects_product_that_became_unavailable(self):
        Product.objects.filter(pk=self.saree.pk).update(is_active=False)

        response = self.client.patch(cart_item_url(self.item.id), {"quantity": 1}, format="json")

        self.assertEqual(response.status_code, 400)

    def test_removes_item(self):
        response = self.client.delete(cart_item_url(self.item.id))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(CartItem.objects.filter(pk=self.item.id).exists())
        self.assertEqual(response.data["data"]["cart"]["items"], [])

    def test_clears_only_own_cart(self):
        put_in_cart(self.customer, self.dupatta, 1)

        response = self.client.delete(CART_CLEAR_URL)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(CartItem.objects.filter(cart__customer=self.customer).exists())
        self.assertTrue(CartItem.objects.filter(pk=self.other_item.id).exists())

    def test_cannot_touch_another_customers_cart_item(self):
        update = self.client.patch(cart_item_url(self.other_item.id), {"quantity": 3}, format="json")
        delete = self.client.delete(cart_item_url(self.other_item.id))

        self.assertEqual(update.status_code, 404)
        self.assertEqual(delete.status_code, 404)
        self.other_item.refresh_from_db()
        self.assertEqual(self.other_item.quantity, 1)


class CartPermissionTests(CartApiTestCase):

    def test_guest_cannot_access_cart(self):
        self.client.credentials()

        self.assertEqual(self.client.get(CART_URL).status_code, 401)
        self.assertEqual(
            self.client.post(CART_ITEMS_URL, {"product_id": self.saree.id}, format="json").status_code,
            401,
        )

    def test_seller_and_admin_cannot_use_customer_cart(self):
        item = put_in_cart(self.customer, self.saree, 1)
        for user in (self.seller, self.admin):
            self.authenticate(user)
            self.assertEqual(self.client.get(CART_URL).status_code, 403)
            self.assertEqual(self.client.delete(cart_item_url(item.id)).status_code, 403)
        self.assertTrue(CartItem.objects.filter(pk=item.id).exists())

    def test_cart_operations_never_change_stock(self):
        self.client.post(CART_ITEMS_URL, {"product_id": self.saree.id, "quantity": 5}, format="json")
        self.client.delete(CART_CLEAR_URL)

        self.assertEqual(Inventory.objects.get(product=self.saree).available_quantity, 10)
