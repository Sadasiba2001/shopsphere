from rest_framework import status

from src.shops_app.models import Shop
from src.shops_app.tests.helpers import (
    COMPLETE_SHOP_DETAILS,
    CREATE_URL,
    ShopApiTestCase,
    create_seller,
    create_shop,
)


class ShopCreationTests(ShopApiTestCase):

    def test_seller_creates_shop_in_draft(self):
        self.authenticate(self.seller)

        response = self.client.post(CREATE_URL, COMPLETE_SHOP_DETAILS, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        shop_data = response.data["data"]["shop"]
        self.assertEqual(shop_data["approval_status"], Shop.ApprovalStatus.DRAFT)
        self.assertEqual(shop_data["slug"], "asha-handlooms")
        self.assertFalse(shop_data["can_sell"])
        self.assertNotIn("owner", shop_data)
        self.assertEqual(Shop.objects.get().owner, self.seller)

    def test_name_is_enough_to_create_a_draft(self):
        self.authenticate(self.seller)

        response = self.client.post(CREATE_URL, {"name": "Quick Draft"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["shop"]["country"], "IN")

    def test_customer_cannot_create_shop(self):
        self.authenticate(self.customer)

        response = self.client.post(CREATE_URL, COMPLETE_SHOP_DETAILS, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Shop.objects.exists())

    def test_admin_cannot_create_shop(self):
        self.authenticate(self.admin)

        response = self.client.post(CREATE_URL, COMPLETE_SHOP_DETAILS, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_user_cannot_create_shop(self):
        response = self.client.post(CREATE_URL, COMPLETE_SHOP_DETAILS, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Shop.objects.exists())

    def test_seller_cannot_create_second_shop(self):
        create_shop(self.seller)
        self.authenticate(self.seller)

        response = self.client.post(CREATE_URL, {"name": "Second Shop"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Shop.objects.filter(owner=self.seller).count(), 1)

    def test_owner_in_payload_is_rejected(self):
        other_seller = create_seller(email="other.seller@example.com")
        self.authenticate(self.seller)

        response = self.client.post(CREATE_URL, {**COMPLETE_SHOP_DETAILS, "owner": other_seller.id}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("owner", response.data["errors"])
        self.assertFalse(Shop.objects.exists())

    def test_owner_is_taken_from_authenticated_user(self):
        self.authenticate(self.seller)

        self.client.post(CREATE_URL, COMPLETE_SHOP_DETAILS, format="json")

        self.assertEqual(Shop.objects.get().owner_id, self.seller.id)

    def test_approval_fields_in_payload_are_rejected(self):
        self.authenticate(self.seller)

        response = self.client.post(
            CREATE_URL,
            {**COMPLETE_SHOP_DETAILS, "approval_status": "APPROVED", "reviewed_by": self.admin.id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.data["errors"]), {"approval_status", "reviewed_by"})
        self.assertFalse(Shop.objects.exists())

    def test_duplicate_names_get_unique_slugs(self):
        create_shop(create_seller(email="first@example.com"), name="Asha Handlooms", slug="asha-handlooms")
        self.authenticate(self.seller)

        response = self.client.post(CREATE_URL, COMPLETE_SHOP_DETAILS, format="json")

        self.assertEqual(response.data["data"]["shop"]["slug"], "asha-handlooms-2")

    def test_rejects_invalid_business_details(self):
        self.authenticate(self.seller)

        response = self.client.post(
            CREATE_URL,
            {
                "name": "Bad Data",
                "business_email": "not-an-email",
                "business_phone": "abc",
                "gst_number": "123",
                "postal_code": "!",
                "country": "IND",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            set(response.data["errors"]),
            {"business_email", "business_phone", "gst_number", "postal_code", "country"},
        )

    def test_gst_number_is_normalized_and_unique(self):
        create_shop(create_seller(email="first@example.com"), gst_number="27AAPFU0939F1ZV")
        self.authenticate(self.seller)

        response = self.client.post(
            CREATE_URL,
            {**COMPLETE_SHOP_DETAILS, "gst_number": "27aapfu0939f1zv"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("gst_number", response.data["errors"])
        self.assertFalse(Shop.objects.filter(owner=self.seller).exists())
