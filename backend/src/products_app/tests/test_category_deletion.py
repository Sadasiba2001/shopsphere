from rest_framework import status

from src.cart_app.tests.helpers import CART_URL, put_in_cart
from src.coupons_app.models import Coupon, DiscountType
from src.inventory_app.models import Inventory, StockMovement
from src.inventory_app.tests.helpers import ADMIN_INVENTORY_URL, MY_INVENTORY_URL, create_stocked_product
from src.orders_app.models import Order, OrderItem
from src.orders_app.tests.helpers import OrderApiTestCase, admin_order_url, order_url
from src.products_app.models import Category, Product, ProductImage
from src.products_app.tests.helpers import (
    ADMIN_CATEGORIES_URL,
    ADMIN_PRODUCTS_URL,
    MY_PRODUCTS_URL,
    PRODUCTS_URL,
    ProductApiTestCase,
    admin_category_url,
    admin_product_url,
    category_products_url,
    create_category,
    create_product,
    my_product_url,
    product_detail_url,
)

BULK_DELETE_URL = f"{ADMIN_CATEGORIES_URL}bulk-delete/"
HISTORY_MODELS = (ProductImage, Inventory, StockMovement, Order, OrderItem)


def records(model, *ignored):
    return [
        {name: value for name, value in row.items() if name not in ignored}
        for row in model.objects.order_by("pk").values()
    ]


class CategoryTreeMixin:

    def setUp(self):
        super().setUp()
        self.men = create_category(name="Men")
        self.clothing = create_category(name="Clothing", parent=self.men)
        self.shirts = create_category(name="Shirts", parent=self.clothing)
        self.trousers = create_category(name="Trousers", parent=self.clothing)

    def delete(self, category):
        return self.client.delete(admin_category_url(category.id))

    def bulk_delete(self, *category_ids):
        return self.client.post(BULK_DELETE_URL, {"categories": list(category_ids)}, format="json")

    def category_ids(self):
        return set(Category.objects.values_list("id", flat=True))


class SingleCategoryDeletionTests(CategoryTreeMixin, ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.admin)

    def test_category_without_products_is_deleted(self):
        others = self.category_ids() - {self.shirts.id}

        response = self.delete(self.shirts)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "Category deleted successfully.")
        self.assertEqual(
            response.data["data"], {"deleted_category_ids": [self.shirts.id], "unassigned_product_count": 0}
        )
        self.assertEqual(self.category_ids(), others)
        self.assertEqual(self.delete(self.shirts).status_code, status.HTTP_404_NOT_FOUND)

    def test_products_are_kept_and_unassigned(self):
        create_product(self.shop, self.shirts, sku="S-1")
        create_product(self.other_shop, self.shirts, sku="S-2", is_active=False)
        unrelated = create_product(self.shop, self.trousers, sku="T-1")
        before = records(Product, "category_id")

        response = self.delete(self.shirts)

        self.assertEqual(response.data["data"]["unassigned_product_count"], 2)
        self.assertIn("2 products are now unassigned", response.data["message"])
        self.assertEqual(records(Product, "category_id"), before)
        self.assertEqual(Product.objects.filter(category__isnull=True).count(), 2)
        unrelated.refresh_from_db()
        self.assertEqual(unrelated.category_id, self.trousers.id)

    def test_category_with_children_is_blocked(self):
        before = self.category_ids()

        response = self.delete(self.clothing)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("Shirts, Trousers", response.data["message"])
        self.assertEqual(self.category_ids(), before)

    def test_parent_can_be_deleted_after_its_children(self):
        for category in (self.shirts, self.trousers, self.clothing, self.men):
            self.assertEqual(self.delete(category).status_code, status.HTTP_200_OK)

        self.assertEqual(self.category_ids(), {self.category.id})

    def test_category_used_by_a_coupon_is_blocked(self):
        coupon = Coupon.objects.create(code="SHIRT10", discount_type=DiscountType.PERCENTAGE, discount_value=10)
        coupon.categories.add(self.shirts)

        for response in (self.delete(self.shirts), self.bulk_delete(self.shirts.id, self.trousers.id)):
            self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
            self.assertIn("SHIRT10", response.data["errors"][next(iter(response.data["errors"]))][0])
        self.assertEqual(coupon.categories.count(), 1)
        self.assertTrue(Category.objects.filter(pk=self.trousers.id).exists())


class BulkCategoryDeletionTests(CategoryTreeMixin, ProductApiTestCase):

    def setUp(self):
        super().setUp()
        create_product(self.shop, self.shirts, sku="S-1")
        create_product(self.shop, self.trousers, sku="T-1")
        create_product(self.other_shop, self.category, sku="X-1")
        self.authenticate(self.admin)

    def assert_rejected(self, response, status_code):
        self.assertEqual(response.status_code, status_code)
        self.assertEqual(Category.objects.count(), 5)
        self.assertFalse(Product.objects.filter(category__isnull=True).exists())

    def test_several_categories_are_deleted_with_a_summary(self):
        response = self.bulk_delete(self.shirts.id, self.category.id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(response.data["data"]["deleted_category_ids"]), {self.shirts.id, self.category.id})
        self.assertEqual(response.data["data"]["unassigned_product_count"], 2)
        self.assertIn("2 categories deleted successfully.", response.data["message"])
        self.assertEqual(self.category_ids(), {self.men.id, self.clothing.id, self.trousers.id})
        self.assertEqual(Product.objects.count(), 3)
        self.assertEqual(Product.objects.get(sku="T-1").category_id, self.trousers.id)

    def test_complete_hierarchy_is_deleted_in_any_order(self):
        response = self.bulk_delete(self.men.id, self.trousers.id, self.clothing.id, self.shirts.id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["unassigned_product_count"], 2)
        self.assertEqual(self.category_ids(), {self.category.id})
        self.assertEqual(Product.objects.filter(category__isnull=True).count(), 2)

    def test_unselected_child_rejects_the_whole_request(self):
        response = self.bulk_delete(self.category.id, self.men.id, self.clothing.id, self.shirts.id)

        self.assert_rejected(response, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data["errors"]["blocking_category_ids"], [self.clothing.id])
        detail = response.data["errors"]["categories"]
        self.assertEqual(len(detail), 1)
        self.assertIn("Men › Clothing: It has 1 subcategory", detail[0])
        self.assertIn("Trousers", detail[0])
        self.assertNotIn("Shirts", detail[0])

    def test_every_blocking_category_is_reported(self):
        women = create_category(name="Women")
        create_category(name="Skirts", parent=women)

        response = self.bulk_delete(self.men.id, women.id)

        self.assertEqual(response.data["errors"]["blocking_category_ids"], [self.men.id, women.id])
        self.assertIn("2 of them", response.data["message"])

    def test_unknown_ids_reject_the_whole_request(self):
        response = self.bulk_delete(self.shirts.id, 9998, 9999)

        self.assert_rejected(response, status.HTTP_400_BAD_REQUEST)
        self.assertIn("9998, 9999", response.data["errors"]["categories"][0])

    def test_malformed_requests_are_rejected(self):
        payloads = (
            {},
            {"categories": []},
            {"categories": ["shirts"]},
            {"categories": [self.shirts.id, 0]},
            {"categories": [self.shirts.id, None]},
            {"categories": self.shirts.id},
            {"categories": list(range(1, 502))},
            {"categories": [self.shirts.id], "force": True},
        )
        for payload in payloads:
            with self.subTest(payload=str(payload)[:60]):
                response = self.client.post(BULK_DELETE_URL, payload, format="json")
                self.assert_rejected(response, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_ids_are_processed_once(self):
        response = self.bulk_delete(self.shirts.id, self.shirts.id, self.trousers.id)

        self.assertEqual(response.data["data"]["deleted_category_ids"], [self.shirts.id, self.trousers.id])
        self.assertEqual(response.data["data"]["unassigned_product_count"], 2)

    def test_query_count_does_not_grow_with_the_selection(self):
        leaves = [create_category(name=f"Leaf {number}", slug=f"leaf-{number}") for number in range(10)]
        with self.assertNumQueries(13):
            self.assertEqual(self.bulk_delete(*[leaf.id for leaf in leaves]).status_code, status.HTTP_200_OK)

    def test_only_admins_delete_categories(self):
        for user, expected in ((None, 401), (self.seller, 403), (self.customer, 403)):
            with self.subTest(user=user):
                self.client.credentials()
                if user:
                    self.authenticate(user)
                self.assert_rejected(self.delete(self.shirts), expected)
                self.assert_rejected(self.bulk_delete(self.shirts.id), expected)


class CategoryDeletionHistoryTests(CategoryTreeMixin, OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.shirt = create_stocked_product(self.shop, self.shirts, sku="SHIRT-1", quantity=5)
        ProductImage.objects.create(product=self.shirt, image="products/shirt.webp", is_primary=True)
        self.order = self.place((self.saree, 1), (self.shirt, 2))
        self.history = {model: records(model) for model in HISTORY_MODELS}
        self.authenticate(self.admin)

    def assert_history_unchanged(self):
        for model, before in self.history.items():
            with self.subTest(model=model.__name__):
                self.assertTrue(before)
                self.assertEqual(records(model), before)
        self.assertEqual(self.client.get(admin_order_url(self.order.id)).status_code, status.HTTP_200_OK)
        self.authenticate(self.customer)
        self.assertEqual(self.client.get(order_url(self.order.id)).status_code, status.HTTP_200_OK)

    def test_single_deletion_keeps_images_stock_and_orders(self):
        self.assertEqual(self.delete(self.shirts).status_code, status.HTTP_200_OK)

        self.assert_history_unchanged()

    def test_bulk_deletion_keeps_images_stock_and_orders(self):
        ids = [self.men.id, self.clothing.id, self.shirts.id, self.trousers.id, self.category.id]
        self.assertEqual(self.bulk_delete(*ids).status_code, status.HTTP_200_OK)

        self.assertFalse(Category.objects.exists())
        self.assert_history_unchanged()


class UnassignedProductTests(CategoryTreeMixin, ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_stocked_product(self.shop, None, sku="U-1", quantity=5)
        self.shirt = create_stocked_product(self.shop, self.shirts, sku="S-1", quantity=5)

    def ids(self, url, **filters):
        response = self.client.get(url, filters)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {item.get("product", item)["id"] for item in response.data["data"]["results"]}

    def patch(self, **changes):
        self.authenticate(self.seller)
        response = self.client.patch(my_product_url(self.product.id), changes, format="json")
        self.product.refresh_from_db()
        return response

    def test_customers_still_see_the_product(self):
        self.assertEqual(self.ids(PRODUCTS_URL), {self.product.id, self.shirt.id})
        detail = self.client.get(product_detail_url(self.product.slug))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIsNone(detail.data["data"]["product"]["category"])

    def test_inactive_unassigned_product_stays_hidden(self):
        Product.objects.filter(pk=self.product.id).update(is_active=False)

        self.assertEqual(self.ids(PRODUCTS_URL), {self.shirt.id})
        self.assertEqual(self.client.get(product_detail_url(self.product.slug)).status_code, 404)

    def test_category_filters_leave_the_product_out(self):
        filters = {"category": self.men.id}

        self.assertEqual(self.ids(PRODUCTS_URL, **filters), {self.shirt.id})
        self.assertEqual(self.ids(category_products_url("men")), {self.shirt.id})
        self.authenticate(self.seller)
        self.assertEqual(self.ids(MY_PRODUCTS_URL, **filters), {self.shirt.id})
        self.assertEqual(self.ids(MY_INVENTORY_URL, **filters), {self.shirt.id})
        self.authenticate(self.admin)
        self.assertEqual(self.ids(ADMIN_PRODUCTS_URL, **filters), {self.shirt.id})
        self.assertEqual(self.ids(ADMIN_INVENTORY_URL, **filters), {self.shirt.id})

    def test_seller_and_admin_views_include_the_product(self):
        for user, list_url, detail_url, inventory_url in (
            (self.seller, MY_PRODUCTS_URL, my_product_url(self.product.id), MY_INVENTORY_URL),
            (self.admin, ADMIN_PRODUCTS_URL, admin_product_url(self.product.id), ADMIN_INVENTORY_URL),
        ):
            with self.subTest(user=user):
                self.authenticate(user)
                self.assertIn(self.product.id, self.ids(list_url))
                self.assertIn(self.product.id, self.ids(inventory_url))
                self.assertIsNone(self.client.get(detail_url).data["data"]["product"]["category"])

    def test_seller_edits_the_product_without_choosing_a_category(self):
        response = self.patch(name="Renamed")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual((self.product.name, self.product.category_id), ("Renamed", None))

    def test_seller_assigns_a_new_category(self):
        response = self.patch(category=self.trousers.id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.product.category_id, self.trousers.id)

    def test_seller_cannot_clear_a_category(self):
        self.patch(category=self.trousers.id)

        response = self.patch(category=None)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.product.category_id, self.trousers.id)

    def test_product_can_still_be_in_a_cart(self):
        put_in_cart(self.customer, self.product, 1)
        self.authenticate(self.customer)

        self.assertEqual(self.client.get(CART_URL).status_code, status.HTTP_200_OK)
