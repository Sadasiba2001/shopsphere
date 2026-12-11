from rest_framework import status

from src.shops_app.models import Shop
from src.shops_app.tests.helpers import (
    RESUBMIT_URL,
    SUBMIT_URL,
    ShopApiTestCase,
    create_shop,
)


class ShopSubmissionTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)

    def test_seller_submits_complete_draft(self):
        shop = create_shop(self.seller)

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["shop"]["approval_status"], Shop.ApprovalStatus.PENDING)
        shop.refresh_from_db()
        self.assertEqual(shop.approval_status, Shop.ApprovalStatus.PENDING)
        self.assertIsNotNone(shop.submitted_at)

    def test_incomplete_shop_cannot_be_submitted(self):
        create_shop(self.seller, business_email="", city="")

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data["errors"]), {"business_email", "city"})
        self.assertEqual(Shop.objects.get().approval_status, Shop.ApprovalStatus.DRAFT)

    def test_submit_without_shop_returns_not_found(self):
        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_submit_pending_shop_again(self):
        create_shop(self.seller, Shop.ApprovalStatus.PENDING)

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_cannot_submit_approved_shop(self):
        create_shop(self.seller, Shop.ApprovalStatus.APPROVED)

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Shop.objects.get().approval_status, Shop.ApprovalStatus.APPROVED)

    def test_cannot_submit_suspended_shop(self):
        create_shop(self.seller, Shop.ApprovalStatus.SUSPENDED)

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Shop.objects.get().approval_status, Shop.ApprovalStatus.SUSPENDED)

    def test_rejected_shop_must_use_resubmit(self):
        create_shop(self.seller, Shop.ApprovalStatus.REJECTED)

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)


class ShopResubmissionTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)

    def test_rejected_shop_can_be_corrected_and_resubmitted(self):
        shop = create_shop(self.seller, Shop.ApprovalStatus.REJECTED, rejection_reason="Address incomplete.")

        update = self.client.patch("/api/shops/me/", {"address": "12 Weavers Lane, Block B"}, format="json")
        response = self.client.post(RESUBMIT_URL)

        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        shop.refresh_from_db()
        self.assertEqual(shop.approval_status, Shop.ApprovalStatus.PENDING)
        self.assertEqual(shop.rejection_reason, "")
        self.assertIsNotNone(shop.submitted_at)

    def test_rejected_shop_can_be_resubmitted_without_changes(self):
        shop = create_shop(self.seller, Shop.ApprovalStatus.REJECTED, rejection_reason="Please confirm the address.")
        details_before = Shop.objects.filter(pk=shop.pk).values("name", "address", "updated_at").get()

        response = self.client.post(RESUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        shop.refresh_from_db()
        self.assertEqual(shop.approval_status, Shop.ApprovalStatus.PENDING)
        self.assertEqual(shop.rejection_reason, "")
        self.assertEqual((shop.name, shop.address), (details_before["name"], details_before["address"]))

    def test_incomplete_rejected_shop_cannot_be_resubmitted(self):
        create_shop(self.seller, Shop.ApprovalStatus.REJECTED, postal_code="")

        response = self.client.post(RESUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("postal_code", response.data["errors"])

    def test_only_rejected_shops_can_be_resubmitted(self):
        for approval_status in (
            Shop.ApprovalStatus.DRAFT,
            Shop.ApprovalStatus.PENDING,
            Shop.ApprovalStatus.APPROVED,
            Shop.ApprovalStatus.SUSPENDED,
        ):
            with self.subTest(approval_status=approval_status):
                Shop.objects.all().delete()
                create_shop(self.seller, approval_status)

                response = self.client.post(RESUBMIT_URL)

                self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
                self.assertEqual(Shop.objects.get().approval_status, approval_status)
