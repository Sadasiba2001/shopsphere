from decimal import Decimal

from django.urls import reverse
from rest_framework import status

from src.coupons_app.tests.helpers import create_coupon
from src.inventory_app.models import MovementType
from src.inventory_app.services.inventory_service import InventoryService
from src.inventory_app.tests.helpers import (
    ADMIN_INVENTORY_URL,
    ADMIN_LOW_STOCK_URL,
    ADMIN_MOVEMENTS_URL,
    MY_INVENTORY_URL,
    MY_LOW_STOCK_URL,
    admin_inventory_url,
    create_stocked_product,
    my_inventory_url,
)
from src.orders_app.tests.helpers import ADMIN_ORDERS_URL, SELLER_ORDERS_URL, OrderApiTestCase
from src.payments_app.models import Payment
from src.payments_app.tests.helpers import ADMIN_PAYMENTS_URL, PaymentApiTestCase
from src.returns_app.models import ReturnReason, ReturnRequest
from src.reviews_app.models import ProductReview
from src.shops_app.tests.helpers import ADMIN_LIST_URL as ADMIN_SHOPS_URL

USERS_URL = reverse("users:admin-list")
COUPONS_URL = reverse("coupons:admin-collection")
SELLER_REVIEWS_URL = reverse("reviews:seller-list")
ADMIN_REVIEWS_URL = reverse("reviews:admin-list")
SELLER_RETURNS_URL = reverse("returns:seller-list")
ADMIN_RETURNS_URL = reverse("returns:admin-list")


def product_id(inventory):
    return inventory["product"]["id"]


class OrderingAssertions:

    def results(self, url, **params):
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return response.data["data"]["results"]

    def assert_orderings(self, url, orderings, key=lambda row: row["id"], default="newest"):
        self.assertEqual([key(row) for row in self.results(url)], orderings[default])
        for ordering, expected in orderings.items():
            with self.subTest(url=url, ordering=ordering):
                self.assertEqual([key(row) for row in self.results(url, ordering=ordering)], expected)
        rejected = self.client.get(url, {"ordering": "unknown"})
        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ordering", rejected.data["errors"])


class InventoryOrderingTests(OrderingAssertions, OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.zari = create_stocked_product(self.shop, self.category, sku="Z-1", quantity=4, name="Zari border")
        self.anklet = create_stocked_product(self.shop, self.category, sku="A-1", quantity=2, name="Anklet")

    def test_stock_levels(self):
        saree, zari, anklet = self.saree.id, self.zari.id, self.anklet.id
        self.authenticate(self.seller)

        self.assert_orderings(
            MY_INVENTORY_URL,
            {
                "newest": [anklet, zari, saree],
                "oldest": [saree, zari, anklet],
                "name": [anklet, saree, zari],
                "-name": [zari, saree, anklet],
                "quantity": [anklet, zari, saree],
                "-quantity": [saree, zari, anklet],
            },
            key=product_id,
        )

    def test_low_stock_starts_with_the_lowest_quantity(self):
        orderings = {
            "newest": [self.anklet.id, self.zari.id],
            "oldest": [self.zari.id, self.anklet.id],
            "quantity": [self.anklet.id, self.zari.id],
            "-quantity": [self.zari.id, self.anklet.id],
        }
        self.authenticate(self.seller)
        self.assert_orderings(MY_LOW_STOCK_URL, orderings, key=product_id, default="quantity")

        self.authenticate(self.admin)
        dupatta = self.dupatta.id
        self.assert_orderings(
            ADMIN_LOW_STOCK_URL,
            {
                "quantity": [self.anklet.id, dupatta, self.zari.id],
                "-quantity": [self.zari.id, dupatta, self.anklet.id],
                "name": [self.anklet.id, dupatta, self.zari.id],
            },
            key=product_id,
            default="quantity",
        )

    def test_admin_inventory(self):
        self.authenticate(self.admin)

        self.assert_orderings(
            ADMIN_INVENTORY_URL,
            {
                "newest": [self.anklet.id, self.zari.id, self.dupatta.id, self.saree.id],
                "-quantity": [self.saree.id, self.zari.id, self.dupatta.id, self.anklet.id],
            },
            key=product_id,
        )

    def test_stock_movements(self):
        service = InventoryService()
        service.stock_in(self.seller, self.saree.id, 5)
        service.stock_out(self.seller, self.saree.id, 1, "Damaged")
        orderings = {
            "newest": [MovementType.STOCK_OUT, MovementType.STOCK_IN],
            "oldest": [MovementType.STOCK_IN, MovementType.STOCK_OUT],
        }

        def movement_type(movement):
            return movement["movement_type"]

        self.authenticate(self.seller)
        self.assert_orderings(my_inventory_url(self.saree.id, "movements"), orderings, key=movement_type)
        self.authenticate(self.admin)
        self.assert_orderings(ADMIN_MOVEMENTS_URL, orderings, key=movement_type)
        self.assert_orderings(admin_inventory_url(self.saree.id, "product-movements"), orderings, key=movement_type)


class OrderOrderingTests(OrderingAssertions, OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.large = self.place((self.saree, 2), (self.dupatta, 1))
        self.small = self.place((self.saree, 1), customer=self.other_customer, address=self.other_address)

    def test_seller_orders(self):
        self.authenticate(self.seller)

        self.assert_orderings(
            SELLER_ORDERS_URL,
            {"newest": [self.small.id, self.large.id], "oldest": [self.large.id, self.small.id]},
        )

    def test_admin_orders(self):
        self.authenticate(self.admin)

        self.assert_orderings(
            ADMIN_ORDERS_URL,
            {
                "newest": [self.small.id, self.large.id],
                "oldest": [self.large.id, self.small.id],
                "amount": [self.small.id, self.large.id],
                "-amount": [self.large.id, self.small.id],
            },
        )
        by_shop = self.results(ADMIN_ORDERS_URL, shop=self.shop.id, ordering="-amount")
        self.assertEqual([order["id"] for order in by_shop], [self.large.id, self.small.id])


class ReviewOrderingTests(OrderingAssertions, OrderApiTestCase):

    def test_seller_and_admin_reviews(self):
        high = ProductReview.objects.create(product=self.saree, customer=self.customer, rating=5)
        low = ProductReview.objects.create(product=self.saree, customer=self.other_customer, rating=2)
        orderings = {
            "newest": [low.id, high.id],
            "oldest": [high.id, low.id],
            "rating": [low.id, high.id],
            "-rating": [high.id, low.id],
        }

        self.authenticate(self.seller)
        self.assert_orderings(SELLER_REVIEWS_URL, orderings)
        self.authenticate(self.admin)
        self.assert_orderings(ADMIN_REVIEWS_URL, orderings)


class PaymentAndReturnOrderingTests(OrderingAssertions, PaymentApiTestCase):

    def setUp(self):
        super().setUp()
        self.large = self.place((self.saree, 3))
        self.small = self.place((self.saree, 1), customer=self.other_customer, address=self.other_address)

    def test_admin_payments(self):
        self.initiate(self.large, self.customer)
        self.initiate(self.small, self.other_customer)
        large = Payment.objects.get(order=self.large).id
        small = Payment.objects.get(order=self.small).id
        self.authenticate(self.admin)

        self.assert_orderings(
            ADMIN_PAYMENTS_URL,
            {
                "newest": [small, large],
                "oldest": [large, small],
                "amount": [small, large],
                "-amount": [large, small],
            },
        )

    def test_seller_and_admin_returns(self):
        large, small = (
            ReturnRequest.objects.create(
                reference=f"RET-{order.id}",
                order_item=order.items.get(),
                customer=order.customer,
                reason=ReturnReason.DAMAGED,
                refund_amount=amount,
            ).id
            for order, amount in ((self.large, Decimal("3599.97")), (self.small, Decimal("1199.99")))
        )
        orderings = {
            "newest": [small, large],
            "oldest": [large, small],
            "amount": [small, large],
            "-amount": [large, small],
        }

        self.authenticate(self.seller)
        self.assert_orderings(SELLER_RETURNS_URL, orderings)
        self.authenticate(self.admin)
        self.assert_orderings(ADMIN_RETURNS_URL, orderings)


class AdminDirectoryOrderingTests(OrderingAssertions, OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.admin)

    def test_shops(self):
        self.shop.name, self.other_shop.name = "Zari House", "Asha Textiles"
        self.shop.save()
        self.other_shop.save()
        zari, asha = self.shop.id, self.other_shop.id

        self.assert_orderings(
            ADMIN_SHOPS_URL,
            {"newest": [asha, zari], "oldest": [zari, asha], "name": [asha, zari], "-name": [zari, asha]},
        )

    def test_coupons(self):
        zeal = create_coupon("ZEAL10").id
        amber = create_coupon("AMBER5").id

        self.assert_orderings(
            COUPONS_URL,
            {"newest": [amber, zeal], "oldest": [zeal, amber], "code": [amber, zeal], "-code": [zeal, amber]},
        )

    def test_users(self):
        self.customer.first_name, self.other_customer.first_name = "Zoya", "Asha"
        self.customer.save()
        self.other_customer.save()
        customer, other = self.customer.id, self.other_customer.id

        def customers(ordering=None):
            params = {"role": "CUSTOMER", **({"ordering": ordering} if ordering else {})}
            return [user["id"] for user in self.results(USERS_URL, **params)]

        self.assertEqual(customers(), [other, customer])
        self.assertEqual(customers("oldest"), [customer, other])
        self.assertEqual(customers("name"), [other, customer])
        self.assertEqual(customers("-name"), [customer, other])
        self.assertEqual(self.client.get(USERS_URL, {"ordering": "email"}).status_code, status.HTTP_400_BAD_REQUEST)
