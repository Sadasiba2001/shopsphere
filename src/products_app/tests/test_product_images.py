from pathlib import Path
from unittest import mock

from cloudinary.exceptions import BadRequest
from cloudinary.exceptions import Error as CloudinaryError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import DatabaseError
from django.test import override_settings
from rest_framework import status

from src.common.storage.image_validation import MAX_IMAGE_SIZE_BYTES
from src.common.tests.cloudinary_helpers import API_SECRET, MockCloudinaryMixin, cloudinary_url
from src.products_app.models import ProductImage
from src.products_app.repositories.product_image_repository import ProductImageRepository
from src.products_app.services import product_image_service
from src.products_app.services.product_image_service import ProductImageService
from src.products_app.tests.helpers import (
    JPEG_BYTES,
    PNG_BYTES,
    ProductApiTestCase,
    TemporaryMediaMixin,
    create_product,
    my_image_url,
    my_images_url,
    my_product_url,
    product_detail_url,
    uploaded_image,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class ProductImageTestCase(MockCloudinaryMixin, TemporaryMediaMixin, ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.product = create_product(self.shop, self.category, sku="S-1")
        self.other_product = create_product(self.other_shop, self.category, sku="O-1")

    def upload(self, product_id, image=None, **fields):
        return self.client.post(
            my_images_url(product_id),
            {"image": image or uploaded_image(), **fields},
            format="multipart",
        )

    def delete_image(self, product_id, image_id):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(my_image_url(product_id, image_id))


class ProductImageUploadTests(ProductImageTestCase):

    def test_first_valid_upload_is_stored_in_cloudinary_and_becomes_main_image(self):
        self.authenticate(self.seller)

        response = self.upload(self.product.id, alt_text="Front view")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        image_data = response.data["data"]["image"]
        self.assertEqual(set(image_data), {"id", "image", "alt_text", "is_primary", "created_at"})
        self.assertTrue(image_data["is_primary"])
        self.assertEqual(image_data["image"], cloudinary_url("shopsphere/products/image001"))
        self.assertNotIn(API_SECRET, str(response.data))
        stored = ProductImage.objects.get()
        self.assertEqual(stored.image, image_data["image"])
        self.assertEqual(stored.image_public_id, "shopsphere/products/image001")
        self.assertEqual(self.cloudinary.upload.call_args.kwargs["folder"], "shopsphere/products")
        detail = self.client.get(product_detail_url(self.product.slug))
        self.assertEqual(detail.data["data"]["product"]["main_image"], image_data["image"])

    def test_jpeg_upload_and_primary_switch(self):
        self.authenticate(self.seller)
        first = self.upload(self.product.id)

        second = self.upload(
            self.product.id,
            uploaded_image("photo.jpg", JPEG_BYTES, "image/jpeg"),
            is_primary="true",
        )

        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        primary_ids = list(ProductImage.objects.filter(is_primary=True).values_list("id", flat=True))
        self.assertEqual(primary_ids, [second.data["data"]["image"]["id"]])
        self.assertNotEqual(primary_ids[0], first.data["data"]["image"]["id"])

    def test_invalid_files_are_rejected_before_upload(self):
        self.authenticate(self.seller)
        cases = (
            uploaded_image("notes.txt", b"plain text", "text/plain"),
            uploaded_image("fake.png", b"<?php echo 'x'; ?>", "image/png"),
            uploaded_image("script.svg", b"<svg onload=alert(1)>", "image/svg+xml"),
            uploaded_image("empty.png", b"", "image/png"),
            uploaded_image("big.jpg", JPEG_BYTES + b"\x00" * MAX_IMAGE_SIZE_BYTES, "image/jpeg"),
        )
        for image in cases:
            with self.subTest(name=image.name):
                response = self.upload(self.product.id, image)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("image", response.data["errors"])
        self.assertFalse(ProductImage.objects.exists())
        self.cloudinary.upload.assert_not_called()

    def test_missing_file_is_rejected(self):
        self.authenticate(self.seller)

        response = self.client.post(my_images_url(self.product.id), {}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_image_limit_is_enforced_without_uploading(self):
        self.authenticate(self.seller)
        with mock.patch.object(product_image_service, "MAX_IMAGES_PER_PRODUCT", 1):
            self.upload(self.product.id)
            response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(ProductImage.objects.count(), 1)
        self.assertEqual(self.cloudinary.upload.call_count, 1)

    def test_image_rejected_by_cloudinary_returns_validation_error(self):
        self.cloudinary.upload.side_effect = BadRequest("Invalid image file")
        self.authenticate(self.seller)

        response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data["errors"])
        self.assertFalse(ProductImage.objects.exists())

    def test_failed_cloudinary_upload_saves_nothing(self):
        self.cloudinary.upload.side_effect = CloudinaryError("Socket error")
        self.authenticate(self.seller)

        response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertFalse(ProductImage.objects.exists())

    def test_missing_cloudinary_configuration_returns_clear_error(self):
        self.authenticate(self.seller)

        with override_settings(CLOUDINARY_CLOUD_NAME=""):
            response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["message"], "Image storage is not configured.")
        self.cloudinary.upload.assert_not_called()

    def test_failed_database_save_removes_uploaded_image(self):
        failing_repository = mock.Mock(wraps=ProductImageRepository)
        failing_repository.create.side_effect = DatabaseError("write failed")
        service = ProductImageService(image_repository=failing_repository)

        with self.assertRaises(DatabaseError):
            service.add_image(self.seller, self.product.id, uploaded_image())

        self.assertEqual(self.destroyed_public_ids(), ["shopsphere/products/image001"])
        self.assertFalse(ProductImage.objects.exists())


class ProductImageRemovalTests(ProductImageTestCase):

    def test_seller_removes_own_image_and_next_becomes_primary(self):
        self.authenticate(self.seller)
        first = self.upload(self.product.id).data["data"]["image"]
        second = self.upload(self.product.id).data["data"]["image"]

        response = self.delete_image(self.product.id, first["id"])

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ProductImage.objects.filter(pk=first["id"]).exists())
        self.assertTrue(ProductImage.objects.get(pk=second["id"]).is_primary)
        self.assertEqual(self.destroyed_public_ids(), ["shopsphere/products/image001"])

    def test_failed_cloudinary_cleanup_does_not_fail_removal(self):
        self.authenticate(self.seller)
        image = self.upload(self.product.id).data["data"]["image"]
        self.cloudinary.destroy.side_effect = CloudinaryError("Socket error")

        with self.assertLogs("src.common.storage.cloudinary_service", "WARNING"):
            response = self.delete_image(self.product.id, image["id"])

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ProductImage.objects.exists())

    def test_already_deleted_cloudinary_asset_is_handled(self):
        self.authenticate(self.seller)
        image = self.upload(self.product.id).data["data"]["image"]
        self.cloudinary.destroy.return_value = {"result": "not found"}

        response = self.delete_image(self.product.id, image["id"])

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_seller_cannot_modify_another_sellers_images(self):
        self.authenticate(self.other_seller)
        foreign_image = self.upload(self.other_product.id).data["data"]["image"]
        self.authenticate(self.seller)

        upload_response = self.upload(self.other_product.id)
        delete_response = self.delete_image(self.other_product.id, foreign_image["id"])
        cross_delete = self.delete_image(self.product.id, foreign_image["id"])

        self.assertEqual(upload_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(delete_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(cross_delete.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(ProductImage.objects.filter(product=self.other_product).count(), 1)
        self.assertEqual(self.cloudinary.upload.call_count, 1)
        self.cloudinary.destroy.assert_not_called()

    def test_customer_and_admin_cannot_upload(self):
        for user in (self.customer, self.admin):
            with self.subTest(user=user.email):
                self.authenticate(user)
                self.assertEqual(self.upload(self.product.id).status_code, status.HTTP_403_FORBIDDEN)
        self.cloudinary.upload.assert_not_called()

    def test_suspended_shop_cannot_upload(self):
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)
        self.authenticate(self.seller)

        self.assertEqual(self.upload(self.product.id).status_code, status.HTTP_403_FORBIDDEN)

    def test_images_are_listed_on_seller_product_detail(self):
        self.authenticate(self.seller)
        self.upload(self.product.id)

        response = self.client.get(my_product_url(self.product.id))

        self.assertEqual(len(response.data["data"]["product"]["images"]), 1)


class LegacyLocalImageTests(ProductImageTestCase):

    def setUp(self):
        super().setUp()
        self.legacy_name = default_storage.save("products/2026/01/legacy.png", ContentFile(PNG_BYTES))
        self.legacy_image = ProductImage.objects.create(product=self.product, image=self.legacy_name, is_primary=True)

    def test_legacy_local_image_url_still_works(self):
        response = self.client.get(product_detail_url(self.product.slug))

        self.assertEqual(
            response.data["data"]["product"]["main_image"],
            f"http://testserver/media/{self.legacy_name}",
        )

    def test_removing_legacy_image_deletes_local_file_only(self):
        self.authenticate(self.seller)
        stored_path = Path(default_storage.path(self.legacy_name))

        response = self.delete_image(self.product.id, self.legacy_image.id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(stored_path.exists())
        self.cloudinary.destroy.assert_not_called()
