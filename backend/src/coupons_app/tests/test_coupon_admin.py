from datetime import timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from src.cart_app.tests.helpers import CartApiTestCase
from src.coupons_app.models import Coupon, DiscountType
from src.coupons_app.tests.helpers import create_coupon

COUPONS_URL = reverse("coupons:admin-collection")


def coupon_url(coupon_id, action="detail"):
    return reverse(f"coupons:admin-{action}", args=[coupon_id])


class CouponAdminTests(CartApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.admin)

    def create(self, **changes):
        body = {"code": "save10", "discount_type": "PERCENTAGE", "discount_value": "10", **changes}
        return self.client.post(COUPONS_URL, body, format="json")

    def test_admin_creates_a_coupon_with_limits_and_scope(self):
        response = self.create(
            maximum_discount="200",
            minimum_order_amount="500",
            usage_limit=100,
            usage_limit_per_customer=2,
            ends_at=(timezone.now() + timedelta(days=7)).isoformat(),
            products=[self.saree.id],
            categories=[self.category.id],
            shops=[self.shop.id],
        )

        self.assertEqual(response.status_code, 201, response.data)
        coupon = response.data["data"]["coupon"]
        self.assertEqual((coupon["code"], coupon["state"], coupon["times_used"]), ("SAVE10", "ACTIVE", 0))
        self.assertEqual(coupon["products"], [{"id": self.saree.id, "name": self.saree.name}])
        self.assertEqual(Coupon.objects.get().created_by, self.admin)

    def test_invalid_settings_are_rejected(self):
        now = timezone.now()
        cases = (
            {"code": "a b"},
            {"code": "AB"},
            {"discount_value": "0"},
            {"discount_value": "101"},
            {"discount_type": "OTHER"},
            {"discount_type": "FIXED", "maximum_discount": "10"},
            {"minimum_order_amount": "-1"},
            {"usage_limit": 0},
            {"starts_at": now.isoformat(), "ends_at": (now - timedelta(days=1)).isoformat()},
            {"products": [99999]},
            {"times_used": 5},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertEqual(self.create(**changes).status_code, 400)
        self.assertFalse(Coupon.objects.exists())

    def test_code_is_unique_regardless_of_case(self):
        self.create()

        self.assertEqual(self.create(code="SAVE10").status_code, 409)

    def test_admin_edits_a_coupon(self):
        coupon = create_coupon(products=[self.saree])

        response = self.client.patch(
            coupon_url(coupon.id),
            {"discount_value": "25", "products": [], "shops": [self.shop.id]},
            format="json",
        )

        updated = response.data["data"]["coupon"]
        self.assertEqual((updated["discount_value"], updated["products"]), ("25.00", []))
        self.assertEqual([shop["id"] for shop in updated["shops"]], [self.shop.id])

    def test_edit_is_checked_against_saved_settings(self):
        coupon = create_coupon(discount_type=DiscountType.FIXED, discount_value=Decimal("500"))

        for changes in ({"discount_type": "PERCENTAGE"}, {"maximum_discount": "5"}, {"code": "OTHER"}, {}):
            with self.subTest(changes=changes):
                self.assertEqual(self.client.patch(coupon_url(coupon.id), changes, format="json").status_code, 400)

    def test_admin_deactivates_and_activates(self):
        coupon = create_coupon()

        hidden = self.client.post(coupon_url(coupon.id, "deactivate")).data["data"]["coupon"]
        shown = self.client.post(coupon_url(coupon.id, "activate")).data["data"]["coupon"]

        self.assertEqual((hidden["state"], shown["state"]), ("INACTIVE", "ACTIVE"))

    def test_list_is_searchable_and_shows_state(self):
        now = timezone.now()
        create_coupon("SUMMER", starts_at=now + timedelta(days=1))
        create_coupon("WINTER", starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=1))

        found = self.client.get(COUPONS_URL, {"search": "summ"}).data["data"]["results"]
        states = {coupon["code"]: coupon["state"] for coupon in self.client.get(COUPONS_URL).data["data"]["results"]}

        self.assertEqual([coupon["code"] for coupon in found], ["SUMMER"])
        self.assertEqual(states, {"SUMMER": "SCHEDULED", "WINTER": "EXPIRED"})

    def test_only_admins_manage_coupons(self):
        coupon = create_coupon()
        for user in (self.customer, self.seller):
            self.authenticate(user)
            with self.subTest(role=user.role):
                self.assertEqual(self.client.get(COUPONS_URL).status_code, 403)
                self.assertEqual(self.create(code="NEW").status_code, 403)
                self.assertEqual(self.client.patch(coupon_url(coupon.id), {}, format="json").status_code, 403)
                self.assertEqual(self.client.post(coupon_url(coupon.id, "deactivate")).status_code, 403)

    def test_unknown_coupon_returns_not_found(self):
        self.assertEqual(self.client.get(coupon_url(99999)).status_code, 404)
        self.assertEqual(self.client.post(coupon_url(99999, "activate")).status_code, 404)

    def test_database_rejects_invalid_coupons(self):
        now = timezone.now()
        cases = (
            {"discount_value": Decimal("0")},
            {"discount_value": Decimal("101")},
            {"discount_type": DiscountType.FIXED, "maximum_discount": Decimal("5")},
            {"starts_at": now, "ends_at": now},
            {"usage_limit": 0},
        )
        for fields in cases:
            with self.subTest(fields=fields), self.assertRaises(IntegrityError), transaction.atomic():
                create_coupon(**fields)
