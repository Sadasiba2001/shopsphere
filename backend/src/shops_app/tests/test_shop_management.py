from rest_framework import status

from src.shops_app.models import Shop
from src.shops_app.tests.helpers import (
    MY_SHOP_URL,
    ShopApiTestCase,
    admin_url,
    create_seller,
    create_shop,
    set_status,
)


class ShopRetrievalTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller, name="Asha Handlooms")
        self.other_seller = create_seller(email="other.seller@example.com")
        self.other_shop = create_shop(self.other_seller, name="Other Shop")

    def test_seller_views_own_shop_with_status(self):
        self.authenticate(self.seller)

        response = self.client.get(MY_SHOP_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        shop_data = response.data["data"]["shop"]
        self.assertEqual(shop_data["id"], self.shop.id)
        self.assertEqual(shop_data["approval_status"], Shop.ApprovalStatus.DRAFT)
        self.assertNotIn("reviewed_by", shop_data)

    def test_seller_cannot_select_another_shop_through_query(self):
        self.authenticate(self.seller)

        response = self.client.get(MY_SHOP_URL, {"id": self.other_shop.id, "shop_id": self.other_shop.id})

        self.assertEqual(response.data["data"]["shop"]["id"], self.shop.id)

    def test_seller_cannot_view_another_shop_through_admin_endpoint(self):
        self.authenticate(self.seller)

        response = self.client.get(admin_url(self.other_shop.id))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_seller_without_shop_gets_not_found(self):
        self.authenticate(create_seller(email="new.seller@example.com"))

        response = self.client.get(MY_SHOP_URL)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(response.data["success"])

    def test_seller_sees_rejection_reason(self):
        rejected_seller = create_seller(email="rejected@example.com")
        create_shop(rejected_seller, Shop.ApprovalStatus.REJECTED, rejection_reason="GST certificate unreadable.")
        self.authenticate(rejected_seller)

        response = self.client.get(MY_SHOP_URL)

        self.assertEqual(response.data["data"]["shop"]["approval_status"], Shop.ApprovalStatus.REJECTED)
        self.assertEqual(response.data["data"]["shop"]["rejection_reason"], "GST certificate unreadable.")

    def test_customer_cannot_access_seller_shop_endpoints(self):
        self.authenticate(self.customer)

        self.assertEqual(self.client.get(MY_SHOP_URL).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.patch(MY_SHOP_URL, {"name": "Hijack"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )


class ShopUpdateTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller)
        self.authenticate(self.seller)

    def test_seller_updates_permitted_fields(self):
        response = self.client.patch(
            MY_SHOP_URL,
            {"description": "Organic cotton", "city": "Mumbai", "gst_number": "27aapfu0939f1zv"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.shop.refresh_from_db()
        self.assertEqual((self.shop.description, self.shop.city), ("Organic cotton", "Mumbai"))
        self.assertEqual(self.shop.gst_number, "27AAPFU0939F1ZV")

    def test_slug_does_not_change_when_name_changes(self):
        original_slug = self.shop.slug

        self.client.patch(MY_SHOP_URL, {"name": "Renamed Shop"}, format="json")

        self.shop.refresh_from_db()
        self.assertEqual(self.shop.name, "Renamed Shop")
        self.assertEqual(self.shop.slug, original_slug)

    def test_seller_cannot_change_approval_status(self):
        response = self.client.patch(MY_SHOP_URL, {"approval_status": "APPROVED"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("approval_status", response.data["errors"])
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, Shop.ApprovalStatus.DRAFT)

    def test_seller_cannot_change_ownership(self):
        other_seller = create_seller(email="other.seller@example.com")

        response = self.client.patch(MY_SHOP_URL, {"owner": other_seller.id}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.owner_id, self.seller.id)

    def test_seller_cannot_change_review_fields(self):
        response = self.client.patch(
            MY_SHOP_URL,
            {
                "reviewed_by": self.admin.id,
                "reviewed_at": "2026-01-01T00:00:00Z",
                "rejection_reason": "x",
                "suspension_reason": "x",
                "suspended_at": "2026-01-01T00:00:00Z",
                "slug": "new",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            set(response.data["errors"]),
            {"reviewed_by", "reviewed_at", "rejection_reason", "suspension_reason", "suspended_at", "slug"},
        )

    def test_rejects_empty_update(self):
        response = self.client.patch(MY_SHOP_URL, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pending_shop_is_locked(self):
        Shop.objects.filter(pk=self.shop.pk).update(approval_status=Shop.ApprovalStatus.PENDING)

        response = self.client.patch(MY_SHOP_URL, {"description": "Changed"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_suspended_shop_is_locked(self):
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)

        response = self.client.patch(MY_SHOP_URL, {"description": "Changed"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_approved_shop_allows_contact_details_only(self):
        Shop.objects.filter(pk=self.shop.pk).update(approval_status=Shop.ApprovalStatus.APPROVED)

        allowed = self.client.patch(MY_SHOP_URL, {"business_phone": "9123456780"}, format="json")
        locked = self.client.patch(MY_SHOP_URL, {"name": "New Legal Name"}, format="json")

        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertEqual(locked.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("name", locked.data["errors"])
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.name, "Asha Handlooms")

    def test_rejects_gst_number_used_by_another_shop(self):
        create_shop(create_seller(email="first@example.com"), gst_number="27AAPFU0939F1ZV")

        response = self.client.patch(MY_SHOP_URL, {"gst_number": "27AAPFU0939F1ZV"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("gst_number", response.data["errors"])
