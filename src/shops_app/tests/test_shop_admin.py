from rest_framework import status

from src.shops_app.models import Shop
from src.shops_app.repositories.shop_repository import ShopRepository
from src.shops_app.tests.helpers import (
    ADMIN_LIST_URL,
    ShopApiTestCase,
    admin_url,
    create_seller,
    create_shop,
)


class AdminShopReviewTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller, Shop.ApprovalStatus.PENDING)
        self.authenticate(self.admin)

    def test_admin_approves_pending_shop_and_review_is_recorded(self):
        response = self.client.post(admin_url(self.shop.id, "approve"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        shop_data = response.data["data"]["shop"]
        self.assertEqual(shop_data["approval_status"], Shop.ApprovalStatus.APPROVED)
        self.assertTrue(shop_data["can_sell"])
        self.assertEqual(shop_data["reviewed_by"]["id"], self.admin.id)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.reviewed_by, self.admin)
        self.assertIsNotNone(self.shop.reviewed_at)

    def test_admin_rejects_pending_shop_with_reason(self):
        response = self.client.post(
            admin_url(self.shop.id, "reject"),
            {"reason": "GST certificate is unreadable."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, Shop.ApprovalStatus.REJECTED)
        self.assertEqual(self.shop.rejection_reason, "GST certificate is unreadable.")
        self.assertEqual(self.shop.reviewed_by, self.admin)
        self.assertIsNotNone(self.shop.reviewed_at)

    def test_rejection_requires_reason(self):
        for payload in ({}, {"reason": ""}, {"reason": "   "}):
            with self.subTest(payload=payload):
                response = self.client.post(admin_url(self.shop.id, "reject"), payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("reason", response.data["errors"])
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, Shop.ApprovalStatus.PENDING)

    def test_cannot_approve_draft_shop(self):
        draft_shop = create_shop(create_seller(email="draft@example.com"))

        response = self.client.post(admin_url(draft_shop.id, "approve"))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        draft_shop.refresh_from_db()
        self.assertEqual(draft_shop.approval_status, Shop.ApprovalStatus.DRAFT)

    def test_cannot_approve_already_approved_shop(self):
        self.client.post(admin_url(self.shop.id, "approve"))

        response = self.client.post(admin_url(self.shop.id, "approve"))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_cannot_reject_approved_shop(self):
        self.client.post(admin_url(self.shop.id, "approve"))

        response = self.client.post(admin_url(self.shop.id, "reject"), {"reason": "Too late"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_unknown_shop_returns_not_found(self):
        response = self.client.post(admin_url(999999, "approve"))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_status_changed_concurrently_is_not_overwritten(self):
        moved = ShopRepository.update_status_if(
            self.shop.id,
            frozenset({Shop.ApprovalStatus.DRAFT}),
            Shop.ApprovalStatus.APPROVED,
        )

        self.assertFalse(moved)
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, Shop.ApprovalStatus.PENDING)

    def test_admin_views_shop_details_with_owner(self):
        response = self.client.get(admin_url(self.shop.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["shop"]["owner"]["email"], self.seller.email)


class AdminShopSuspensionTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller, Shop.ApprovalStatus.APPROVED)
        self.authenticate(self.admin)

    def test_admin_suspends_and_reactivates_shop(self):
        suspended = self.client.post(admin_url(self.shop.id, "suspend"))

        self.assertEqual(suspended.status_code, status.HTTP_200_OK)
        self.assertEqual(suspended.data["data"]["shop"]["approval_status"], Shop.ApprovalStatus.SUSPENDED)
        self.assertFalse(suspended.data["data"]["shop"]["can_sell"])

        reactivated = self.client.post(admin_url(self.shop.id, "reactivate"))

        self.assertEqual(reactivated.status_code, status.HTTP_200_OK)
        self.assertEqual(reactivated.data["data"]["shop"]["approval_status"], Shop.ApprovalStatus.APPROVED)
        self.assertTrue(reactivated.data["data"]["shop"]["can_sell"])

    def test_invalid_admin_transitions_are_rejected(self):
        invalid_cases = (
            (Shop.ApprovalStatus.DRAFT, "suspend"),
            (Shop.ApprovalStatus.PENDING, "suspend"),
            (Shop.ApprovalStatus.REJECTED, "suspend"),
            (Shop.ApprovalStatus.APPROVED, "reactivate"),
            (Shop.ApprovalStatus.PENDING, "reactivate"),
            (Shop.ApprovalStatus.SUSPENDED, "approve"),
            (Shop.ApprovalStatus.REJECTED, "approve"),
        )
        for current_status, action in invalid_cases:
            with self.subTest(status=current_status, action=action):
                Shop.objects.filter(pk=self.shop.pk).update(approval_status=current_status, rejection_reason="Reason")

                response = self.client.post(admin_url(self.shop.id, action), {"reason": "x"}, format="json")

                self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
                self.shop.refresh_from_db()
                self.assertEqual(self.shop.approval_status, current_status)


class AdminShopListTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        create_shop(self.seller, Shop.ApprovalStatus.PENDING)
        for index in range(3):
            create_shop(create_seller(email=f"seller{index}@example.com"), Shop.ApprovalStatus.APPROVED)
        self.authenticate(self.admin)

    def test_lists_all_shops_paginated(self):
        response = self.client.get(ADMIN_LIST_URL, {"page_size": 2})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["count"], 4)
        self.assertEqual(len(data["results"]), 2)
        self.assertIsNotNone(data["next"])

    def test_filters_by_status(self):
        response = self.client.get(ADMIN_LIST_URL, {"status": "PENDING"})

        self.assertEqual(response.data["data"]["count"], 1)
        self.assertEqual(response.data["data"]["results"][0]["owner"]["id"], self.seller.id)

    def test_rejects_unknown_status_filter(self):
        response = self.client.get(ADMIN_LIST_URL, {"status": "OPEN"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_out_of_range_page_returns_not_found(self):
        response = self.client.get(ADMIN_LIST_URL, {"page": 99})

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(response.data["success"])
