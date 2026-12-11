from cloudinary.exceptions import BadRequest
from cloudinary.exceptions import Error as CloudinaryError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import override_settings
from rest_framework import status

from src.common.tests.cloudinary_helpers import API_SECRET, MockCloudinaryMixin, cloudinary_url
from src.products_app.models import ProductImage
from src.products_app.tests.helpers import (
    PNG_BYTES,
    my_image_url,
    my_product_url,
    product_detail_url,
    replace_image_url,
    uploaded_image,
)
from src.products_app.tests.test_product_images import ProductImageTestCase

FIRST_ID = "shopsphere/products/image001"
SECOND_ID = "shopsphere/products/image002"


class CloudinaryProductImageTests(MockCloudinaryMixin, ProductImageTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)

    def delete_image(self, image_id):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(my_image_url(self.product.id, image_id))

    def test_upload_stores_cloudinary_urls_and_no_local_file(self):
        response = self.upload(self.product.id, alt_text="Front view")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        image_data = response.data["data"]["image"]
        self.assertEqual(image_data["image"], cloudinary_url(FIRST_ID))
        self.assertIn("w_400", image_data["thumbnail"])
        self.assertNotIn("image_public_id", image_data)
        self.assertNotIn(API_SECRET, str(response.data))
        self.assertEqual(ProductImage.objects.get().image_public_id, FIRST_ID)
        self.assertEqual(self.stored_files(), [])
        detail = self.client.get(product_detail_url(self.product.slug))
        self.assertEqual(detail.data["data"]["product"]["main_image"], cloudinary_url(FIRST_ID))

    def test_provider_errors_save_nothing(self):
        cases = (
            (BadRequest("Invalid image file"), status.HTTP_400_BAD_REQUEST),
            (CloudinaryError("Socket error"), status.HTTP_502_BAD_GATEWAY),
        )
        for error, expected_status in cases:
            with self.subTest(error=type(error).__name__):
                self.cloudinary.upload.side_effect = error

                self.assertEqual(self.upload(self.product.id).status_code, expected_status)
                self.assertFalse(ProductImage.objects.exists())

    def test_missing_configuration_returns_clear_error(self):
        with override_settings(CLOUDINARY_CLOUD_NAME=""):
            response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["message"], "Image storage is not configured.")

    def test_replacing_removes_the_old_asset_only(self):
        image = self.upload(self.product.id).data["data"]["image"]

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                replace_image_url(self.product.id, image["id"]), {"image": uploaded_image()}, format="multipart"
            )

        self.assertEqual(response.data["data"]["image"]["image"], cloudinary_url(SECOND_ID))
        self.assertEqual(self.destroyed_public_ids(), [FIRST_ID])

    def test_failed_replacement_keeps_the_current_asset(self):
        image = self.upload(self.product.id).data["data"]["image"]
        self.cloudinary.upload.side_effect = CloudinaryError("Socket error")

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                replace_image_url(self.product.id, image["id"]), {"image": uploaded_image()}, format="multipart"
            )

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(ProductImage.objects.get().image_public_id, FIRST_ID)
        self.cloudinary.destroy.assert_not_called()

    def test_removal_succeeds_when_cleanup_fails(self):
        image = self.upload(self.product.id).data["data"]["image"]
        self.cloudinary.destroy.side_effect = CloudinaryError("Socket error")

        with self.assertLogs("src.common.storage.cloudinary_service", "WARNING"):
            response = self.delete_image(image["id"])

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ProductImage.objects.exists())

    def test_deleting_the_product_removes_its_assets(self):
        self.upload(self.product.id)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(my_product_url(self.product.id))

        self.assertEqual(response.data["data"]["result"], "DELETED")
        self.assertEqual(self.destroyed_public_ids(), [FIRST_ID])

    def test_images_saved_locally_still_work_after_switching(self):
        name = default_storage.save("products/2026/01/local.png", ContentFile(PNG_BYTES))
        image = ProductImage.objects.create(product=self.product, image=name, is_primary=True)

        detail = self.client.get(product_detail_url(self.product.slug)).data["data"]["product"]
        self.assertEqual(detail["main_image"], f"http://testserver/media/{name}")
        self.assertEqual(detail["main_thumbnail"], detail["main_image"])
        self.assertEqual(self.delete_image(image.id).status_code, status.HTTP_200_OK)
        self.assertFalse(default_storage.exists(name))
        self.cloudinary.destroy.assert_not_called()
