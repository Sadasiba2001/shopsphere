from django.urls import reverse

from src.cart_app.models import CartItem
from src.cart_app.tests.helpers import CART_ITEMS_URL, CART_URL, CHECKOUT_PREVIEW_URL, put_in_cart
from src.inventory_app.models import Inventory, MovementType, StockMovement
from src.inventory_app.tests.helpers import MY_INVENTORY_URL, MY_LOW_STOCK_URL, admin_inventory_url, my_inventory_url
from src.orders_app.tests.helpers import OrderApiTestCase, order_url
from src.products_app.models import Product, ProductImage, ProductVariant
from src.products_app.tests.helpers import (
    MY_PRODUCTS_URL,
    PRODUCTS_URL,
    default_variant,
    my_product_url,
    product_detail_url,
    product_payload,
)

OPTION_CHOICES_URL = reverse("products:option-choices")


def variants_url(product):
    return reverse("products:my-variants", args=[product.id])


def variant_url(variant, action=None):
    name = "products:my-variant-detail" if action is None else f"products:my-variant-{action}"
    return reverse(name, args=[variant.product_id, variant.id])


def stock_url(variant, action=None, role="my"):
    name = f"inventory:{role}-variant-{action or 'detail'}"
    return reverse(name, args=[variant.product_id, variant.id])


def quantity_of(variant):
    return Inventory.objects.get(variant=variant).available_quantity


class VariantTestCase(OrderApiTestCase):

    def add_options(self, *options, product=None, user=None):
        self.authenticate(user or self.seller)
        body = {"options": [{"size": size, "color": color, "initial_quantity": stock} for size, color, stock in options]}
        return self.client.post(variants_url(product or self.saree), body, format="json")

    def option(self, size="", color="", product=None):
        return ProductVariant.objects.get(product=product or self.saree, size=size, color=color)

    def add_red_sizes(self):
        response = self.add_options(("M", "Red", 4), ("L", "Red", 2), ("M", "Blue", 0))
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]["product"]

    def add_to_cart(self, **body):
        self.authenticate(self.customer)
        return self.client.post(CART_ITEMS_URL, body, format="json")


class SellerVariantTests(VariantTestCase):

    def test_choices_list_sizes_and_colours(self):
        self.client.force_authenticate(None)

        data = self.client.get(OPTION_CHOICES_URL).data["data"]

        self.assertIn("M", data["size_groups"][0]["sizes"])
        self.assertIn({"name": "Red", "swatch": "#dc2626"}, data["colors"])

    def test_product_is_created_with_options_and_their_stock(self):
        self.authenticate(self.seller)
        options = [{"size": "S", "initial_quantity": 3}, {"size": "M"}]

        response = self.client.post(PRODUCTS_URL, product_payload(self.category, options=options), format="json")

        self.assertEqual(response.status_code, 201, response.data)
        product = response.data["data"]["product"]
        self.assertEqual([(item["size"], item["available_quantity"]) for item in product["variants"]], [("S", 3), ("M", 0)])
        self.assertEqual(product["available_quantity"], 3)
        self.assertFalse(default_variant(Product.objects.get(pk=product["id"])).is_active)

    def test_single_stock_and_options_cannot_be_combined(self):
        self.authenticate(self.seller)
        payload = product_payload(self.category, options=[{"size": "S"}], initial_quantity=5)

        response = self.client.post(PRODUCTS_URL, payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("initial_quantity", response.data["errors"])

    def test_adding_options_replaces_the_single_stock(self):
        product = self.add_red_sizes()

        self.assertEqual(product["available_quantity"], 6)
        self.assertTrue(product["has_options"])
        default = default_variant(self.saree)
        self.assertFalse(default.is_active)
        self.assertEqual(quantity_of(default), 0)
        movement = StockMovement.objects.get(inventory__variant=default)
        self.assertEqual((movement.movement_type, movement.previous_quantity), (MovementType.ADJUSTMENT, 10))

    def test_invalid_options_are_rejected(self):
        for options in ([], [{"size": "Huge"}], [{"color": "Sparkle"}], [{"initial_quantity": 2}], [{"size": "M", "price": 5}]):
            with self.subTest(options=options):
                self.authenticate(self.seller)
                response = self.client.post(variants_url(self.saree), {"options": options}, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertTrue(default_variant(self.saree).is_active)

    def test_repeated_options_are_rejected(self):
        self.assertEqual(self.add_options(("M", "", 1), ("M", "", 2)).status_code, 409)
        self.add_options(("M", "", 1))

        self.assertEqual(self.add_options(("M", "", 2)).status_code, 409)
        self.assertEqual(quantity_of(self.option("M")), 1)

    def test_active_options_need_the_same_details(self):
        self.add_options(("M", "", 1))

        response = self.add_options(("L", "Red", 1))

        self.assertEqual(response.status_code, 409)
        self.assertFalse(ProductVariant.objects.filter(size="L").exists())

    def test_turning_off_every_option_brings_back_the_single_stock(self):
        self.add_options(("M", "", 4))
        option = self.option("M")

        response = self.client.post(variant_url(option, "deactivate"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["product"]["available_quantity"], 0)
        self.assertTrue(default_variant(self.saree).is_active)
        self.assertEqual(quantity_of(option), 4)

        response = self.client.post(variant_url(option, "activate"))
        self.assertEqual(response.data["data"]["product"]["available_quantity"], 4)
        self.assertFalse(default_variant(self.saree).is_active)

    def test_option_without_history_is_deleted_and_others_are_kept(self):
        self.add_options(("M", "", 4), ("L", "", 0))

        self.assertEqual(self.client.delete(variant_url(self.option("L"))).status_code, 200)
        self.assertFalse(ProductVariant.objects.filter(product=self.saree, size="L").exists())

        option = self.option("M")
        response = self.client.delete(variant_url(option))
        self.assertIn("turned off", response.data["message"])
        option.refresh_from_db()
        self.assertFalse(option.is_active)

    def test_turned_off_option_can_be_added_again_with_more_stock(self):
        self.add_options(("M", "", 4))
        option = self.option("M")
        self.client.post(variant_url(option, "deactivate"))

        self.assertEqual(self.add_options(("M", "", 3)).status_code, 201)
        self.assertEqual(quantity_of(option), 7)

    def test_default_option_cannot_be_changed(self):
        default = default_variant(self.saree)
        self.authenticate(self.seller)

        self.assertEqual(self.client.post(variant_url(default, "deactivate")).status_code, 404)
        self.assertEqual(self.client.delete(variant_url(default)).status_code, 404)

    def test_only_the_owner_can_change_options(self):
        self.add_options(("M", "", 4))
        option = self.option("M")

        self.assertEqual(self.add_options(("L", "", 1), user=self.other_seller).status_code, 404)
        self.assertEqual(self.client.post(variant_url(option, "deactivate")).status_code, 404)
        self.assertEqual(self.client.post(stock_url(option, "adjust"), {"new_quantity": 0, "reason": "x"}).status_code, 404)
        self.assertEqual(self.add_options(("L", "", 1), user=self.customer).status_code, 403)

    def test_product_with_unsold_options_can_be_deleted(self):
        self.add_options(("M", "", 0), product=self.dupatta, user=self.other_seller)
        StockMovement.objects.all().delete()

        response = self.client.delete(my_product_url(self.dupatta.id))

        self.assertEqual(response.data["data"]["result"], "DELETED")


class VariantStockTests(VariantTestCase):

    def test_stock_changes_affect_only_the_chosen_option(self):
        self.add_red_sizes()
        medium, large = self.option("M", "Red"), self.option("L", "Red")

        response = self.client.post(stock_url(medium, "stock-in"), {"quantity": 5})

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["inventory"]["variant"]["label"], "Red, M")
        self.assertEqual((quantity_of(medium), quantity_of(large)), (9, 2))
        movements = self.client.get(stock_url(medium, "movements")).data["data"]["results"]
        self.assertEqual({movement["variant"]["id"] for movement in movements}, {medium.id})

    def test_product_level_stock_change_needs_an_option_when_there_are_several(self):
        self.add_red_sizes()

        response = self.client.post(my_inventory_url(self.saree.id, "stock-in"), {"quantity": 5})

        self.assertEqual(response.status_code, 400)
        self.assertIn("variant_id", response.data["errors"])

    def test_option_of_another_product_is_not_found(self):
        self.add_red_sizes()
        url = reverse("inventory:my-variant-detail", args=[self.saree.id, default_variant(self.dupatta).id])

        self.assertEqual(self.client.get(url).status_code, 404)

    def test_lists_show_each_active_option(self):
        self.add_red_sizes()

        labels = [item["variant"]["label"] for item in self.client.get(MY_INVENTORY_URL).data["data"]["results"]]
        low_stock = [item["variant"]["label"] for item in self.client.get(MY_LOW_STOCK_URL).data["data"]["results"]]

        self.assertCountEqual(labels, ["Red, M", "Red, L", "Blue, M"])
        self.assertEqual(low_stock, ["Blue, M", "Red, L", "Red, M"])

    def test_admin_adjusts_one_option(self):
        self.add_red_sizes()
        medium = self.option("M", "Red")
        self.authenticate(self.admin)

        response = self.client.post(stock_url(medium, "adjust", role="admin"), {"new_quantity": 1, "reason": "Count"})

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(quantity_of(medium), 1)
        self.assertEqual(self.client.get(admin_inventory_url(self.saree.id, "product-movements")).status_code, 200)


class VariantShoppingTests(VariantTestCase):

    def test_customers_see_active_options_without_quantities(self):
        self.add_red_sizes()
        self.client.post(variant_url(self.option("M", "Blue"), "deactivate"))
        self.client.force_authenticate(None)

        product = self.client.get(product_detail_url(self.saree.slug)).data["data"]["product"]

        self.assertEqual([item["label"] for item in product["variants"]], ["Red, M", "Red, L"])
        self.assertNotIn("available_quantity", product["variants"][0])
        self.assertEqual(product["variants"][0]["swatch"], "#dc2626")

    def test_stock_filter_uses_active_options(self):
        self.add_options(("M", "", 0))
        self.client.force_authenticate(None)

        in_stock = self.client.get(PRODUCTS_URL, {"in_stock": "true"}).data["data"]["results"]
        out_of_stock = self.client.get(PRODUCTS_URL, {"in_stock": "false"}).data["data"]["results"]

        self.assertNotIn(self.saree.id, [item["id"] for item in in_stock])
        self.assertIn(self.saree.id, [item["id"] for item in out_of_stock])

    def test_choice_is_required_when_there_are_several_options(self):
        self.add_red_sizes()

        response = self.add_to_cart(product_id=self.saree.id)

        self.assertEqual(response.status_code, 400)
        self.assertIn("variant_id", response.data["errors"])

    def test_option_of_another_product_or_switched_off_is_rejected(self):
        self.add_red_sizes()
        for variant in (default_variant(self.saree), default_variant(self.dupatta)):
            response = self.add_to_cart(product_id=self.saree.id, variant_id=variant.id)
            self.assertEqual(response.status_code, 400)
        self.assertFalse(CartItem.objects.exists())

    def test_each_option_is_its_own_cart_line_with_its_own_stock(self):
        self.add_red_sizes()
        medium, large = self.option("M", "Red"), self.option("L", "Red")
        self.add_to_cart(product_id=self.saree.id, variant_id=medium.id, quantity=2)
        self.add_to_cart(product_id=self.saree.id, variant_id=medium.id, quantity=1)

        cart = self.add_to_cart(product_id=self.saree.id, variant_id=large.id, quantity=2).data["data"]["cart"]

        self.assertEqual([(line["variant"]["label"], line["quantity"]) for line in cart["items"]], [("Red, M", 3), ("Red, L", 2)])
        response = self.add_to_cart(product_id=self.saree.id, variant_id=large.id, quantity=1)
        self.assertEqual(response.status_code, 409)

    def test_cart_line_must_be_chosen_again_after_options_are_added(self):
        item = put_in_cart(self.customer, self.saree, 1)
        self.add_red_sizes()
        self.authenticate(self.customer)

        line = self.client.get(CART_URL).data["data"]["cart"]["items"][0]

        self.assertEqual(line["status"], "OPTION_UNAVAILABLE")
        self.assertIn("Choose", line["problem"])
        response = self.client.patch(reverse("cart:item-detail", args=[item.id]), {"quantity": 2})
        self.assertEqual(response.status_code, 400)
        response = self.client.post(CHECKOUT_PREVIEW_URL, {"address_id": self.address.id})
        self.assertEqual(response.status_code, 409)

    def test_order_keeps_the_choice_and_moves_the_right_stock(self):
        self.add_red_sizes()
        ProductImage.objects.create(product=self.saree, image="main.jpg", is_primary=True)
        ProductImage.objects.create(product=self.saree, image="red.jpg", color="Red")
        medium, large = self.option("M", "Red"), self.option("L", "Red")
        put_in_cart(self.customer, self.saree, 3, medium)

        put_in_cart(self.customer, self.saree, 1, large)
        order = self.place()

        self.assertEqual((quantity_of(medium), quantity_of(large)), (1, 1))
        item = order.items.get(variant=medium)
        self.assertEqual((item.size, item.color, item.product_image), ("M", "Red", "red.jpg"))
        self.assertEqual(item.display_name, f"{self.saree.name} (Red, M)")
        self.authenticate(self.customer)
        items = self.client.get(order_url(order.id)).data["data"]["order"]["shops"][0]["items"]
        self.assertCountEqual([(line["size"], line["color"]) for line in items], [("M", "Red"), ("L", "Red")])

        self.assertEqual(self.client.post(order_url(order.id, "cancel")).status_code, 200)
        self.assertEqual((quantity_of(medium), quantity_of(large)), (4, 2))

    def test_cancelled_order_from_before_options_returns_to_the_single_stock(self):
        order = self.place((self.saree, 2))
        self.add_red_sizes()
        self.authenticate(self.customer)

        self.client.post(order_url(order.id, "cancel"))

        self.assertEqual(quantity_of(default_variant(self.saree)), 2)
        self.authenticate(self.seller)
        product = self.client.get(my_product_url(self.saree.id)).data["data"]["product"]
        self.assertEqual(product["available_quantity"], 6)
        labels = [item["variant"]["label"] for item in self.client.get(MY_INVENTORY_URL).data["data"]["results"]]
        self.assertIn("", labels)

    def test_product_lists_do_not_query_per_option(self):
        self.add_red_sizes()
        self.client.get(MY_PRODUCTS_URL)
        with self.assertNumQueries(6):
            self.client.get(MY_PRODUCTS_URL)
