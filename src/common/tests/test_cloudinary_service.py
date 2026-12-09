from unittest.mock import Mock

from cloudinary.exceptions import BadRequest
from cloudinary.exceptions import Error as CloudinaryError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase, override_settings

from src.common.storage.cloudinary_service import CloudinaryImageStorage, StoredImage
from src.common.storage.exceptions import ImageStorageError, ImageStorageNotConfigured, InvalidImage
from src.common.tests.cloudinary_helpers import API_SECRET, MockCloudinaryMixin, cloudinary_url

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def png_file():
    return SimpleUploadedFile("photo.png", PNG_BYTES, content_type="image/png")


class CloudinaryImageStorageTests(MockCloudinaryMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.storage = CloudinaryImageStorage()

    def test_upload_returns_secure_url_and_public_id(self):
        stored = self.storage.upload(png_file(), "products")

        self.assertEqual(stored, StoredImage(cloudinary_url("shopsphere/products/image001"), "shopsphere/products/image001"))
        options = self.cloudinary.upload.call_args.kwargs
        self.assertEqual(options["folder"], "shopsphere/products")
        self.assertEqual(options["resource_type"], "image")
        self.assertFalse(options["overwrite"])

    def test_missing_configuration_is_reported(self):
        with override_settings(CLOUDINARY_API_SECRET=""):
            storage = CloudinaryImageStorage()
            with self.assertRaises(ImageStorageNotConfigured):
                storage.upload(png_file(), "products")
        self.cloudinary.upload.assert_not_called()

    def test_rejected_upload_is_reported_as_invalid_image(self):
        self.cloudinary.upload.side_effect = BadRequest("Invalid image file")

        with self.assertRaises(InvalidImage):
            self.storage.upload(png_file(), "products")

    def test_failed_upload_is_reported_as_storage_error(self):
        self.cloudinary.upload.side_effect = CloudinaryError("Socket error")

        with self.assertRaises(ImageStorageError):
            self.storage.upload(png_file(), "products")

    def test_delete_treats_missing_asset_as_deleted(self):
        self.cloudinary.destroy.return_value = {"result": "not found"}

        self.assertTrue(self.storage.delete("shopsphere/products/gone"))

    def test_failed_delete_is_logged_without_secrets(self):
        self.cloudinary.destroy.side_effect = CloudinaryError("Socket error")

        with self.assertLogs("src.common.storage.cloudinary_service", "WARNING") as logs:
            deleted = self.storage.delete("shopsphere/products/old")

        self.assertFalse(deleted)
        self.assertNotIn(API_SECRET, "".join(logs.output))

    def test_store_cleans_up_upload_when_persistence_fails(self):
        persist = Mock(side_effect=RuntimeError("database unavailable"))

        with self.assertRaises(RuntimeError):
            self.storage.store(png_file(), "products", persist)

        self.assertEqual(self.destroyed_public_ids(), ["shopsphere/products/image001"])

    def test_replace_deletes_old_image_only_after_commit(self):
        persist = Mock(side_effect=lambda stored: stored)

        with self.captureOnCommitCallbacks(execute=True):
            with transaction.atomic():
                stored = self.storage.replace(png_file(), "products", "shopsphere/products/old", persist)
                self.cloudinary.destroy.assert_not_called()

        persist.assert_called_once_with(stored)
        self.assertEqual(self.destroyed_public_ids(), ["shopsphere/products/old"])

    def test_failed_replace_keeps_old_image(self):
        persist = Mock(side_effect=RuntimeError("database unavailable"))

        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(RuntimeError):
                self.storage.replace(png_file(), "products", "shopsphere/products/old", persist)

        self.assertEqual(self.destroyed_public_ids(), ["shopsphere/products/image001"])

    def test_secure_url_uses_https(self):
        url = self.storage.secure_url("shopsphere/products/item")

        self.assertTrue(url.startswith("https://res.cloudinary.com/demo-cloud/image/upload/"))
        self.assertTrue(url.endswith("shopsphere/products/item"))
