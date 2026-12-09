from rest_framework import status

from src.products_app.models import Category
from src.products_app.tests.helpers import (
    ADMIN_CATEGORIES_URL,
    CATEGORIES_URL,
    ProductApiTestCase,
    admin_category_url,
    create_category,
)


class PublicCategoryTests(ProductApiTestCase):

    def test_anyone_lists_active_categories_only(self):
        create_category(name="Archived", is_active=False)

        response = self.client.get(CATEGORIES_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [category["name"] for category in response.data["data"]["categories"]]
        self.assertEqual(names, ["Sarees"])
        self.assertNotIn("is_active", response.data["data"]["categories"][0])


class AdminCategoryTests(ProductApiTestCase):

    def test_admin_creates_category_with_slug(self):
        self.authenticate(self.admin)

        response = self.client.post(
            ADMIN_CATEGORIES_URL,
            {"name": "Home Decor", "description": "Cushions and rugs"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        category_data = response.data["data"]["category"]
        self.assertEqual(category_data["slug"], "home-decor")
        self.assertTrue(category_data["is_active"])

    def test_duplicate_category_name_is_rejected_case_insensitively(self):
        self.authenticate(self.admin)

        response = self.client.post(ADMIN_CATEGORIES_URL, {"name": "SAREES"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("name", response.data["errors"])

    def test_slug_is_unique_and_never_reserved(self):
        create_category(name="Kids Wear")
        Category.objects.filter(name="Kids Wear").update(name="Old Kids")
        self.authenticate(self.admin)

        duplicate = self.client.post(ADMIN_CATEGORIES_URL, {"name": "Kids Wear"}, format="json")
        reserved = self.client.post(ADMIN_CATEGORIES_URL, {"name": "Admin"}, format="json")

        self.assertEqual(duplicate.data["data"]["category"]["slug"], "kids-wear-2")
        self.assertEqual(reserved.data["data"]["category"]["slug"], "admin-2")

    def test_admin_updates_and_deactivates_category(self):
        self.authenticate(self.admin)

        response = self.client.patch(
            admin_category_url(self.category.id),
            {"name": "Silk Sarees", "is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.category.refresh_from_db()
        self.assertEqual(self.category.name, "Silk Sarees")
        self.assertEqual(self.category.slug, "sarees")
        self.assertFalse(self.category.is_active)

    def test_admin_rename_to_existing_name_is_rejected(self):
        create_category(name="Kurtas")
        self.authenticate(self.admin)

        response = self.client.patch(admin_category_url(self.category.id), {"name": "kurtas"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_admin_lists_all_categories_with_filter(self):
        create_category(name="Archived", is_active=False)
        self.authenticate(self.admin)

        all_categories = self.client.get(ADMIN_CATEGORIES_URL)
        inactive_only = self.client.get(ADMIN_CATEGORIES_URL, {"is_active": "false"})

        self.assertEqual(all_categories.data["data"]["count"], 2)
        self.assertEqual([c["name"] for c in inactive_only.data["data"]["results"]], ["Archived"])

    def test_admin_gets_category_and_unknown_returns_404(self):
        self.authenticate(self.admin)

        self.assertEqual(self.client.get(admin_category_url(self.category.id)).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(admin_category_url(9999)).status_code, status.HTTP_404_NOT_FOUND)

    def test_slug_and_unknown_fields_are_rejected(self):
        self.authenticate(self.admin)

        response = self.client.post(ADMIN_CATEGORIES_URL, {"name": "Toys", "slug": "custom"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("slug", response.data["errors"])

    def test_seller_and_customer_cannot_manage_categories(self):
        for user in (self.seller, self.customer):
            with self.subTest(user=user.email):
                self.authenticate(user)
                requests = (
                    self.client.get(ADMIN_CATEGORIES_URL),
                    self.client.post(ADMIN_CATEGORIES_URL, {"name": "Seller Category"}, format="json"),
                    self.client.patch(admin_category_url(self.category.id), {"name": "Changed"}, format="json"),
                )
                for response in requests:
                    self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Category.objects.filter(name="Seller Category").exists())
        self.category.refresh_from_db()
        self.assertEqual(self.category.name, "Sarees")

    def test_anonymous_user_cannot_manage_categories(self):
        response = self.client.post(ADMIN_CATEGORIES_URL, {"name": "Toys"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_public_category_endpoint_does_not_accept_writes(self):
        self.authenticate(self.seller)

        response = self.client.post(CATEGORIES_URL, {"name": "Toys"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
