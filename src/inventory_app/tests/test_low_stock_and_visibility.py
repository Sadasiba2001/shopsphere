from rest_framework import status

from src.inventory_app.tests.helpers import (
    ADMIN_LOW_STOCK_URL,
    MY_LOW_STOCK_URL,
    InventoryApiTestCase,
    create_stocked_product,
)
from src.products_app.tests.helpers import PRODUCTS_URL, product_detail_url
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class LowStockTests(InventoryApiTestCase):

    def setUp(self):
        super().setUp()
        self.at_threshold = create_stocked_product(self.shop, self.category, sku="T-1", quantity=5)
        self.above_threshold = create_stocked_product(self.shop, self.category, sku="T-2", quantity=6)
        self.out_of_stock = create_stocked_product(self.shop, self.category, sku="T-3", quantity=0)
        self.custom_threshold = create_stocked_product(
            self.shop,
            self.category,
            sku="T-4",
            quantity=40,
            low_stock_threshold=50,
        )
        self.other_low = create_stocked_product(self.other_shop, self.category, sku="O-2", quantity=1)

    def ids(self, url, query=None):
        response = self.client.get(url, query or {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return [item["product"]["id"] for item in response.data["data"]["results"]]

    def test_threshold_detection_includes_equal_and_zero(self):
        self.authenticate(self.seller)

        ids = self.ids(MY_LOW_STOCK_URL)

        self.assertEqual(ids, [self.out_of_stock.id, self.at_threshold.id, self.custom_threshold.id])

    def test_seller_sees_only_own_low_stock(self):
        self.authenticate(self.seller)

        self.assertNotIn(self.other_low.id, self.ids(MY_LOW_STOCK_URL))

    def test_low_stock_flag_on_inventory(self):
        self.authenticate(self.seller)

        response = self.client.get(MY_LOW_STOCK_URL)

        self.assertTrue(all(item["is_low_stock"] for item in response.data["data"]["results"]))

    def test_admin_inspects_low_stock_across_shops(self):
        self.authenticate(self.admin)

        all_low = self.ids(ADMIN_LOW_STOCK_URL)
        other_shop_low = self.ids(ADMIN_LOW_STOCK_URL, {"shop": self.other_shop.id})

        self.assertCountEqual(
            all_low,
            [self.out_of_stock.id, self.at_threshold.id, self.custom_threshold.id, self.other_low.id],
        )
        self.assertEqual(other_shop_low, [self.other_low.id])


class CustomerAvailabilityTests(InventoryApiTestCase):

    def setUp(self):
        super().setUp()
        self.sold_out = create_stocked_product(self.shop, self.category, sku="Z-1", quantity=0)

    def test_public_product_shows_availability_without_exact_quantity(self):
        in_stock = self.client.get(product_detail_url(self.product.slug)).data["data"]["product"]
        sold_out = self.client.get(product_detail_url(self.sold_out.slug)).data["data"]["product"]

        self.assertTrue(in_stock["in_stock"])
        self.assertFalse(sold_out["in_stock"])
        self.assertNotIn("available_quantity", in_stock)

    def test_customer_filters_by_availability(self):
        in_stock = self.client.get(PRODUCTS_URL, {"in_stock": "true"})
        sold_out = self.client.get(PRODUCTS_URL, {"in_stock": "false"})

        self.assertCountEqual([p["id"] for p in in_stock.data["data"]["results"]], [self.product.id, self.other_product.id])
        self.assertEqual([p["id"] for p in sold_out.data["data"]["results"]], [self.sold_out.id])

    def test_stocked_products_of_suspended_shops_stay_hidden(self):
        set_status(self.other_shop, Shop.ApprovalStatus.SUSPENDED)

        response = self.client.get(PRODUCTS_URL, {"in_stock": "true"})

        self.assertEqual([p["id"] for p in response.data["data"]["results"]], [self.product.id])
        self.assertEqual(
            self.client.get(product_detail_url(self.other_product.slug)).status_code,
            status.HTTP_404_NOT_FOUND,
        )
