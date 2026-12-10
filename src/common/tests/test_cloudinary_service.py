from unittest.mock import Mock

from cloudinary.exceptions import BadRequest
from cloudinary.exceptions import Error as CloudinaryError
from django.db import transaction
from django.test import TestCase, override_settings

from src.common.storage.cloudinary_service import CloudinaryImageStorage
from src.common.storage.exceptions import ImageStorageError, ImageStorageNotConfigured, InvalidImage
from src.common.storage.image_processing import ProcessedImage
from src.common.storage.image_storage import StoredImage
from src.common.storage.local_storage import LocalImageStorage
from src.common.storage.storage_selection import delete_after_commit, get_image_storage
from src.common.tests.cloudinary_helpers import API_SECRET, MockCloudinaryMixin, cloudinary_url

PROCESSED = ProcessedImage(content=b"full", thumbnail=b"small", width=1200, height=1200)
PUBLIC_ID = "shopsphere/products/image001"
OLD_IMAGE = StoredImage(image=cloudinary_url("old"), public_id="shopsphere/products/old")


@override_settings(PRODUCT_IMAGE_THUMBNAIL_DIMENSION=400)
class CloudinaryImageStorageTests(MockCloudinaryMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.storage = CloudinaryImageStorage()

    def test_save_returns_secure_urls_and_public_id(self):
        stored = self.storage.save(PROCESSED, "products")

        self.assertEqual(stored.image, cloudinary_url(PUBLIC_ID))
        self.assertEqual(stored.public_id, PUBLIC_ID)
        self.assertEqual(
            stored.thumbnail,
            "https://res.cloudinary.com/demo-cloud/image/upload/"
            f"c_lfill,f_auto,h_400,q_auto,w_400/v1/{PUBLIC_ID}.webp",
        )
        self.cloudinary.upload.assert_called_once()
        options = self.cloudinary.upload.call_args.kwargs
        self.assertEqual(options["folder"], "shopsphere/products")
        self.assertEqual(options["resource_type"], "image")
        self.assertFalse(options["overwrite"])
        self.assertEqual(self.cloudinary.upload.call_args.args[0].read(), b"full")

    def test_missing_configuration_is_reported(self):
        with override_settings(CLOUDINARY_API_SECRET=""):
            storage = CloudinaryImageStorage()
            with self.assertRaises(ImageStorageNotConfigured):
                storage.save(PROCESSED, "products")
        self.cloudinary.upload.assert_not_called()

    def test_rejected_upload_is_reported_as_invalid_image(self):
        self.cloudinary.upload.side_effect = BadRequest("Invalid image file")

        with self.assertRaises(InvalidImage):
            self.storage.save(PROCESSED, "products")

    def test_failed_upload_is_reported_as_storage_error(self):
        self.cloudinary.upload.side_effect = CloudinaryError("Socket error")

        with self.assertRaises(ImageStorageError):
            self.storage.save(PROCESSED, "products")

    def test_delete_treats_missing_asset_as_deleted(self):
        self.cloudinary.destroy.return_value = {"result": "not found"}

        self.assertTrue(self.storage.delete(OLD_IMAGE))

    def test_failed_delete_is_logged_without_secrets(self):
        self.cloudinary.destroy.side_effect = CloudinaryError("Socket error")

        with self.assertLogs("src.common.storage.cloudinary_service", "WARNING") as logs:
            deleted = self.storage.delete(OLD_IMAGE)

        self.assertFalse(deleted)
        self.assertNotIn(API_SECRET, "".join(logs.output))

    def test_store_cleans_up_upload_when_persistence_fails(self):
        persist = Mock(side_effect=RuntimeError("database unavailable"))

        with self.assertRaises(RuntimeError):
            self.storage.store(PROCESSED, "products", persist)

        self.assertEqual(self.destroyed_public_ids(), [PUBLIC_ID])

    def test_old_image_is_deleted_only_after_commit(self):
        with self.captureOnCommitCallbacks(execute=True):
            with transaction.atomic():
                delete_after_commit(OLD_IMAGE)
                self.cloudinary.destroy.assert_not_called()

        self.assertEqual(self.destroyed_public_ids(), [OLD_IMAGE.public_id])


class StorageSelectionTests(TestCase):

    def test_provider_is_selected_by_settings(self):
        with override_settings(PRODUCT_IMAGE_STORAGE="local"):
            self.assertIsInstance(get_image_storage(), LocalImageStorage)
        with override_settings(PRODUCT_IMAGE_STORAGE="cloudinary"):
            self.assertIsInstance(get_image_storage(), CloudinaryImageStorage)
