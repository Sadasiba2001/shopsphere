from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from src.cart_app.tests.helpers import CHECKOUT_PREVIEW_URL, put_in_cart
from src.coupons_app.models import Coupon, CouponRedemption, DiscountType
from src.coupons_app.services.coupon_policy import split_discount
from src.coupons_app.tests.helpers import create_coupon
from src.delivery_app.models import DeliveryPricing
from src.orders_app.models import Order
from src.orders_app.tests.helpers import ORDERS_URL, OrderApiTestCase, order_url
from src.products_app.tests.helpers import create_category


class SplitDiscountTests(SimpleTestCase):

    def test_shares_add_up_and_never_exceed_the_line(self):
        cases = (("10.00", ["33.33", "33.33", "33.34"]), ("0.02", ["0.01", "0.01", "5.00"]), ("5.02", ["0.01", "0.01", "5.00"]))
        for discount, totals in cases:
            with self.subTest(discount=discount):
                lines = [SimpleNamespace(id=index, item_total=Decimal(total)) for index, total in enumerate(totals)]
                shares = split_discount(Decimal(discount), lines)
                self.assertEqual(sum(shares.values()), Decimal(discount))
                self.assertTrue(all(0 <= shares[line.id] <= line.item_total for line in lines))


class CouponCheckoutTests(OrderApiTestCase):

    def fill_cart(self, customer=None):
        put_in_cart(customer or self.customer, self.saree, 1)
        put_in_cart(customer or self.customer, self.dupatta, 1)

    def preview(self, code="SAVE10"):
        body = {"address_id": self.address.id, "coupon_code": code}
        return self.client.post(CHECKOUT_PREVIEW_URL, body, format="json")

    def order(self, code="SAVE10", **extra):
        body = {"address_id": self.address.id, "coupon_code": code, **extra}
        return self.client.post(ORDERS_URL, body, format="json")

    def placed(self, **extra):
        response = self.order(**extra)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]["order"]

    def assert_rejected(self, response, message):
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn(message, response.data["errors"]["coupon_code"][0])

    def test_percentage_coupon_is_the_same_in_preview_and_order(self):
        create_coupon()
        self.fill_cart()

        checkout = self.preview("save10").data["data"]["checkout"]
        order = self.placed(expected_total=checkout["total"])

        self.assertEqual((checkout["coupon_code"], checkout["coupon_discount"]), ("SAVE10", "165.05"))
        self.assertEqual(checkout["total"], "1485.44")
        self.assertEqual((order["coupon_code"], order["coupon_discount"]), ("SAVE10", "165.05"))
        self.assertEqual(order["total_amount"], "1485.44")
        shares = [Decimal(item["coupon_discount"]) for shop in order["shops"] for item in shop["items"]]
        self.assertEqual(sum(shares), Decimal("165.05"))

    def test_checkout_without_a_coupon_is_unchanged(self):
        self.fill_cart()

        checkout = self.preview("").data["data"]["checkout"]

        self.assertEqual((checkout["coupon_code"], checkout["coupon_discount"], checkout["total"]), ("", "0.00", "1650.49"))

    def test_maximum_discount_caps_a_percentage(self):
        create_coupon(discount_value=Decimal("50"), maximum_discount=Decimal("100"))
        self.fill_cart()

        self.assertEqual(self.preview().data["data"]["checkout"]["coupon_discount"], "100.00")

    def test_fixed_coupon_never_makes_the_order_unpayable(self):
        create_coupon(discount_type=DiscountType.FIXED, discount_value=Decimal("5000"))
        self.fill_cart()

        self.assertEqual(self.preview().data["data"]["checkout"]["total"], "1.00")

    def test_delivery_is_not_discounted(self):
        DeliveryPricing.objects.create(charge=Decimal("50"))
        create_coupon(discount_type=DiscountType.FIXED, discount_value=Decimal("5000"))
        self.fill_cart()

        checkout = self.preview().data["data"]["checkout"]

        self.assertEqual((checkout["coupon_discount"], checkout["total"]), ("1650.49", "50.00"))

    def test_scope_limits_the_discount_to_matching_items(self):
        self.fill_cart()
        create_coupon("PRODUCT", products=[self.dupatta])
        create_coupon("SHOP", shops=[self.other_shop])

        for code in ("PRODUCT", "SHOP"):
            with self.subTest(code=code):
                self.assertEqual(self.preview(code).data["data"]["checkout"]["coupon_discount"], "45.05")

    def test_category_scope(self):
        create_coupon(categories=[self.category])
        self.fill_cart()

        self.assertEqual(self.preview().data["data"]["checkout"]["coupon_discount"], "165.05")

    def test_category_scope_covers_descendant_categories(self):
        textiles = create_category(name="Textiles")
        self.category.parent = textiles
        self.category.save()
        create_coupon(categories=[textiles])
        self.fill_cart()

        self.assertEqual(self.preview().data["data"]["checkout"]["coupon_discount"], "165.05")

    def test_unusable_coupons_are_explained(self):
        now = timezone.now()
        create_coupon("OFF", is_active=False)
        create_coupon("LATER", starts_at=now + timedelta(days=1))
        create_coupon("GONE", starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=1))
        create_coupon("BIG", minimum_order_amount=Decimal("5000"))
        create_coupon("SAREES", products=[self.saree])
        put_in_cart(self.customer, self.dupatta, 1)
        cases = {
            "NOPE": "not valid",
            "OFF": "not valid",
            "LATER": "can't be used yet",
            "GONE": "expired",
            "BIG": "at least ₹5000.00",
            "SAREES": "doesn't apply",
        }
        for code, message in cases.items():
            with self.subTest(code=code):
                self.assert_rejected(self.preview(code), message)
                self.assert_rejected(self.order(code), message)
        self.assertFalse(Order.objects.exists())

    def test_usage_limit_is_checked_again_when_the_order_is_placed(self):
        create_coupon(usage_limit=1)
        self.fill_cart()
        self.assertEqual(self.preview().status_code, 200)
        put_in_cart(self.other_customer, self.saree, 1)
        self.authenticate(self.other_customer)
        self.assertEqual(self.order(address_id=self.other_address.id).status_code, 201)

        self.authenticate(self.customer)
        self.assert_rejected(self.order(), "usage limit")
        self.assertEqual(CouponRedemption.objects.count(), 1)

    def test_customer_limit(self):
        create_coupon()
        self.fill_cart()
        self.placed()
        put_in_cart(self.customer, self.saree, 1)

        self.assert_rejected(self.preview(), "already used")

    def test_failed_order_does_not_use_the_coupon(self):
        create_coupon()
        self.fill_cart()

        self.assertEqual(self.order(expected_total="1.00").status_code, 409)
        self.assertFalse(CouponRedemption.objects.exists())

    def test_customer_cannot_send_a_discount(self):
        self.fill_cart()

        self.assertEqual(self.order("", coupon_discount="500").status_code, 400)

    def test_order_keeps_its_discount_after_the_coupon_changes(self):
        coupon = create_coupon()
        self.fill_cart()
        order = self.placed()
        Coupon.objects.filter(pk=coupon.pk).update(discount_value=Decimal("90"), is_active=False)

        self.assertEqual(self.client.get(order_url(order["id"])).data["data"]["order"]["total_amount"], "1485.44")

    def test_partial_cancellation_removes_only_that_items_share(self):
        coupon = create_coupon()
        self.fill_cart()
        order = Order.objects.get(pk=self.placed()["id"])
        kept = self.item_of(order, self.dupatta)
        url = reverse("customer-orders:item-cancel", args=[order.id, self.item_of(order, self.saree).id])

        updated = self.client.post(url, {}, format="json").data["data"]["order"]

        self.assertEqual(Decimal(updated["coupon_discount"]), kept.coupon_discount)
        self.assertEqual(Decimal(updated["total_amount"]), kept.item_total - kept.coupon_discount)
        self.assertEqual(coupon.redemptions.filter(released_at__isnull=True).count(), 1)

    def test_cancelling_the_whole_order_returns_the_coupon(self):
        create_coupon(usage_limit=1)
        self.fill_cart()
        order = self.placed()

        self.client.post(order_url(order["id"], "cancel"), {}, format="json")
        put_in_cart(self.customer, self.saree, 1)

        self.assertEqual(self.preview().status_code, 200)
