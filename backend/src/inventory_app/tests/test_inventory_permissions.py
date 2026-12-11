from rest_framework import status

from src.inventory_app.models import MovementType, StockMovement
from src.inventory_app.tests.helpers import (
    ADMIN_INVENTORY_URL,
    ADMIN_LOW_STOCK_URL,
    ADMIN_MOVEMENTS_URL,
    MY_INVENTORY_URL,
    MY_LOW_STOCK_URL,
    InventoryApiTestCase,
    admin_inventory_url,
    my_inventory_url,
    stock_of,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status

STOCK_PAYLOADS = {
    "stock-in": {"quantity": 1, "reason": "x"},
    "stock-out": {"quantity": 1, "reason": "x"},
    "adjust": {"new_quantity": 1, "reason": "x"},
}


class SellerInventoryPermissionTests(InventoryApiTestCase):

    def seller_requests(self, product_id):
        return [
            ("get", MY_INVENTORY_URL, None),
            ("get", MY_LOW_STOCK_URL, None),
            ("get", my_inventory_url(product_id), None),
            ("patch", my_inventory_url(product_id), {"low_stock_threshold": 1}),
            ("get", my_inventory_url(product_id, "movements"), None),
            *[("post", my_inventory_url(product_id, action), payload) for action, payload in STOCK_PAYLOADS.items()],
        ]

    def send(self, method, url, payload):
        return getattr(self.client, method)(url, payload, format="json")

    def test_anonymous_and_customer_cannot_access_inventory(self):
        for user, expected in ((None, status.HTTP_401_UNAUTHORIZED), (self.customer, status.HTTP_403_FORBIDDEN)):
            self.client.credentials()
            if user is not None:
                self.authenticate(user)
            for method, url, payload in self.seller_requests(self.product.id):
                with self.subTest(user=getattr(user, "email", "anonymous"), method=method, url=url):
                    self.assertEqual(self.send(method, url, payload).status_code, expected)
        self.assertEqual(stock_of(self.product), 20)

    def test_admin_cannot_use_seller_endpoints(self):
        self.authenticate(self.admin)
        for method, url, payload in self.seller_requests(self.product.id):
            with self.subTest(method=method, url=url):
                self.assertEqual(self.send(method, url, payload).status_code, status.HTTP_403_FORBIDDEN)

    def test_seller_cannot_read_or_modify_another_sellers_inventory(self):
        self.authenticate(self.seller)
        for method, url, payload in self.seller_requests(self.other_product.id)[2:]:
            with self.subTest(method=method, url=url):
                self.assertEqual(self.send(method, url, payload).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(stock_of(self.other_product), 7)
        self.assertFalse(StockMovement.objects.exists())

    def test_seller_without_approved_shop_cannot_modify_stock_but_can_read(self):
        self.authenticate(self.seller)
        for approval_status in (
            Shop.ApprovalStatus.DRAFT,
            Shop.ApprovalStatus.PENDING,
            Shop.ApprovalStatus.REJECTED,
            Shop.ApprovalStatus.SUSPENDED,
        ):
            set_status(self.shop, approval_status)
            for action, payload in STOCK_PAYLOADS.items():
                with self.subTest(status=approval_status, action=action):
                    response = self.client.post(my_inventory_url(self.product.id, action), payload, format="json")
                    self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            threshold = self.client.patch(my_inventory_url(self.product.id), {"low_stock_threshold": 1}, format="json")
            self.assertEqual(threshold.status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(self.client.get(my_inventory_url(self.product.id)).status_code, status.HTTP_200_OK)
        self.assertEqual(stock_of(self.product), 20)
        self.assertFalse(StockMovement.objects.exists())

    def test_seller_and_customer_cannot_use_admin_endpoints(self):
        admin_requests = [
            ("get", ADMIN_INVENTORY_URL, None),
            ("get", ADMIN_LOW_STOCK_URL, None),
            ("get", ADMIN_MOVEMENTS_URL, None),
            ("get", admin_inventory_url(self.product.id), None),
            ("get", admin_inventory_url(self.product.id, "product-movements"), None),
            ("post", admin_inventory_url(self.product.id, "adjust"), {"new_quantity": 1, "reason": "x"}),
        ]
        for user in (self.seller, self.customer):
            self.authenticate(user)
            for method, url, payload in admin_requests:
                with self.subTest(user=user.email, url=url):
                    self.assertEqual(self.send(method, url, payload).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(stock_of(self.product), 20)


class AdminInventoryTests(InventoryApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.admin)

    def test_admin_lists_inventory_across_shops(self):
        all_items = self.client.get(ADMIN_INVENTORY_URL)
        one_shop = self.client.get(ADMIN_INVENTORY_URL, {"shop": self.other_shop.id})

        self.assertEqual(all_items.data["data"]["count"], 2)
        self.assertEqual([item["product"]["id"] for item in one_shop.data["data"]["results"]], [self.other_product.id])
        self.assertEqual(one_shop.data["data"]["results"][0]["shop"]["id"], self.other_shop.id)

    def test_admin_views_any_inventory(self):
        response = self.client.get(admin_inventory_url(self.other_product.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["inventory"]["available_quantity"], 7)
        self.assertEqual(self.client.get(admin_inventory_url(9999)).status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_adjustment_records_admin_identity_and_reason(self):
        response = self.client.post(
            admin_inventory_url(self.other_product.id, "adjust"),
            {"new_quantity": 3, "reason": "Audit correction"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        movement = StockMovement.objects.get()
        self.assertEqual(movement.performed_by, self.admin)
        self.assertEqual(movement.reason, "Audit correction")
        self.assertEqual((movement.previous_quantity, movement.new_quantity), (7, 3))
        self.assertEqual(response.data["data"]["movement"]["performed_by"]["email"], self.admin.email)

    def test_admin_adjustment_requires_reason(self):
        response = self.client.post(
            admin_inventory_url(self.product.id, "adjust"),
            {"new_quantity": 3},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(stock_of(self.product), 20)

    def test_admin_inspects_movement_history_across_shops(self):
        self.client.post(admin_inventory_url(self.product.id, "adjust"), {"new_quantity": 19, "reason": "a"}, format="json")
        self.client.post(admin_inventory_url(self.other_product.id, "adjust"), {"new_quantity": 6, "reason": "b"}, format="json")

        all_movements = self.client.get(ADMIN_MOVEMENTS_URL)
        by_shop = self.client.get(ADMIN_MOVEMENTS_URL, {"shop": self.other_shop.id})
        by_product = self.client.get(admin_inventory_url(self.product.id, "product-movements"))
        by_type = self.client.get(ADMIN_MOVEMENTS_URL, {"movement_type": MovementType.STOCK_IN})

        self.assertEqual(all_movements.data["data"]["count"], 2)
        self.assertEqual(by_shop.data["data"]["results"][0]["product_id"], self.other_product.id)
        self.assertEqual(by_product.data["data"]["count"], 1)
        self.assertEqual(by_type.data["data"]["count"], 0)

    def test_seller_sees_admin_adjustment_without_admin_details(self):
        self.client.post(admin_inventory_url(self.product.id, "adjust"), {"new_quantity": 19, "reason": "a"}, format="json")
        self.authenticate(self.seller)

        response = self.client.get(my_inventory_url(self.product.id, "movements"))

        movement = response.data["data"]["results"][0]
        self.assertEqual(movement["performed_by_role"], "ADMIN")
        self.assertNotIn("performed_by", movement)
