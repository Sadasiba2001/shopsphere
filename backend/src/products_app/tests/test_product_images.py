from pathlib import Path
from unittest import mock

from django.core.files.storage import default_storage
from django.db import DatabaseError
from rest_framework import status

from src.common.storage.image_validation import MAX_IMAGE_SIZE_BYTES
from src.products_app.models import ProductImage
from src.products_app.repositories.product_image_repository import ProductImageRepository
from src.products_app.services import product_image_service
from src.products_app.services.product_image_service import ProductImageService
from src.products_app.tests.helpers import (
    JPEG_BYTES,
    ProductApiTestCase,
    TemporaryMediaMixin,
    create_product,
    image_bytes,
    my_image_url,
    my_images_url,
    my_product_url,
    product_detail_url,
    replace_image_url,
    uploaded_image,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class ProductImageTestCase(TemporaryMediaMixin, ProductApiTestCase):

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

    def stored_files(self):
        return [path for path in Path(self.media_root).rglob("*") if path.is_file()]


class ProductImageTests(ProductImageTestCase):

    def test_first_valid_upload_becomes_main_image(self):
        self.authenticate(self.seller)

        response = self.upload(self.product.id, alt_text="Front view")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        image_data = response.data["data"]["image"]
        self.assertTrue(image_data["is_primary"])
        self.assertTrue(image_data["image"].startswith("http://testserver/media/products/"))
        stored = ProductImage.objects.get()
        self.assertTrue(default_storage.exists(stored.image))
        self.assertTrue(default_storage.exists(stored.thumbnail))
        self.assertEqual((image_data["width"], image_data["height"]), (600, 600))
        detail = self.client.get(product_detail_url(self.product.slug))
        self.assertEqual(detail.data["data"]["product"]["main_image"], image_data["image"])
        self.assertEqual(detail.data["data"]["product"]["main_thumbnail"], image_data["thumbnail"])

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

    def test_invalid_file_types_are_rejected(self):
        self.authenticate(self.seller)
        cases = (
            uploaded_image("notes.txt", b"plain text", "text/plain"),
            uploaded_image("fake.png", b"<?php echo 'x'; ?>", "image/png"),
            uploaded_image("script.svg", b"<svg onload=alert(1)>", "image/svg+xml"),
            uploaded_image("empty.png", b"", "image/png"),
            uploaded_image("broken.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 64, "image/png"),
            uploaded_image("truncated.jpg", JPEG_BYTES[:200], "image/jpeg"),
            uploaded_image("tiny.png", image_bytes(size=(599, 599)), "image/png"),
            uploaded_image("wide.png", image_bytes(size=(1200, 800)), "image/png"),
        )
        for image in cases:
            with self.subTest(name=image.name):
                response = self.upload(self.product.id, image)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("image", response.data["errors"])
        self.assertFalse(ProductImage.objects.exists())
        self.assertEqual(self.stored_files(), [])

    def test_oversized_file_is_rejected(self):
        self.authenticate(self.seller)
        oversized = uploaded_image(content=JPEG_BYTES + b"\x00" * MAX_IMAGE_SIZE_BYTES, name="big.jpg")

        response = self.upload(self.product.id, oversized)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(ProductImage.objects.exists())

    def test_missing_file_is_rejected(self):
        self.authenticate(self.seller)

        response = self.client.post(my_images_url(self.product.id), {}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_image_limit_is_enforced(self):
        self.authenticate(self.seller)
        with mock.patch.object(product_image_service, "MAX_IMAGES_PER_PRODUCT", 1):
            self.upload(self.product.id)
            response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(ProductImage.objects.count(), 1)

    def test_seller_removes_own_image_and_next_becomes_primary(self):
        self.authenticate(self.seller)
        first = self.upload(self.product.id).data["data"]["image"]
        second = self.upload(self.product.id).data["data"]["image"]
        removed = ProductImage.objects.get(pk=first["id"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(my_image_url(self.product.id, first["id"]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ProductImage.objects.filter(pk=first["id"]).exists())
        self.assertTrue(ProductImage.objects.get(pk=second["id"]).is_primary)
        self.assertFalse(default_storage.exists(removed.image))
        self.assertFalse(default_storage.exists(removed.thumbnail))

    def test_seller_cannot_modify_another_sellers_images(self):
        self.authenticate(self.other_seller)
        foreign_image = self.upload(self.other_product.id).data["data"]["image"]
        self.authenticate(self.seller)

        upload_response = self.upload(self.other_product.id)
        delete_response = self.client.delete(my_image_url(self.other_product.id, foreign_image["id"]))
        cross_delete = self.client.delete(my_image_url(self.product.id, foreign_image["id"]))

        self.assertEqual(upload_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(delete_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(cross_delete.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(ProductImage.objects.filter(product=self.other_product).count(), 1)

    def test_customer_and_admin_cannot_upload(self):
        for user in (self.customer, self.admin):
            with self.subTest(user=user.email):
                self.authenticate(user)
                self.assertEqual(self.upload(self.product.id).status_code, status.HTTP_403_FORBIDDEN)

    def test_suspended_shop_cannot_upload(self):
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)
        self.authenticate(self.seller)

        self.assertEqual(self.upload(self.product.id).status_code, status.HTTP_403_FORBIDDEN)

    def test_images_are_listed_on_seller_product_detail(self):
        self.authenticate(self.seller)
        self.upload(self.product.id)

        response = self.client.get(my_product_url(self.product.id))

        self.assertEqual(len(response.data["data"]["product"]["images"]), 1)

    def test_failed_database_save_leaves_no_files(self):
        failing_repository = mock.Mock(wraps=ProductImageRepository)
        failing_repository.create.side_effect = DatabaseError("write failed")
        service = ProductImageService(image_repository=failing_repository)

        with self.assertRaises(DatabaseError):
            service.add_image(self.seller, self.product.id, uploaded_image())

        self.assertEqual(self.stored_files(), [])

    def test_storage_failure_returns_clear_error_and_saves_nothing(self):
        self.authenticate(self.seller)
        with mock.patch.object(default_storage, "save", side_effect=PermissionError):
            with self.assertLogs("src.common.storage.local_storage", "WARNING"):
                response = self.upload(self.product.id)

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertFalse(ProductImage.objects.exists())


class ProductImageChangeTests(ProductImageTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.seller)
        self.first = self.upload(self.product.id, alt_text="Front").data["data"]["image"]
        self.second = self.upload(self.product.id).data["data"]["image"]

    def test_main_image_can_be_changed_after_upload(self):
        response = self.client.patch(
            my_image_url(self.product.id, self.second["id"]), {"is_primary": True}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        primary_ids = list(ProductImage.objects.filter(is_primary=True).values_list("id", flat=True))
        self.assertEqual(primary_ids, [self.second["id"]])
        detail = self.client.get(product_detail_url(self.product.slug))
        self.assertEqual(detail.data["data"]["product"]["main_image"], self.second["image"])

    def test_main_image_cannot_be_unset_directly(self):
        for payload in ({"is_primary": False}, {}, {"image": "other.png"}):
            with self.subTest(payload=payload):
                response = self.client.patch(my_image_url(self.product.id, self.first["id"]), payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(ProductImage.objects.get(pk=self.first["id"]).is_primary)

    def test_replacing_keeps_details_and_removes_old_files(self):
        old = ProductImage.objects.get(pk=self.first["id"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                replace_image_url(self.product.id, old.id),
                {"image": uploaded_image("new.jpg", image_bytes("JPEG", (1200, 1200)), "image/jpeg")},
                format="multipart",
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        image_data = response.data["data"]["image"]
        self.assertEqual((image_data["width"], image_data["height"]), (1200, 1200))
        self.assertEqual((image_data["alt_text"], image_data["is_primary"]), ("Front", True))
        self.assertFalse(default_storage.exists(old.image))
        self.assertFalse(default_storage.exists(old.thumbnail))
        self.assertEqual(len(self.stored_files()), 4)

    def test_replacing_keeps_the_image_order(self):
        third = self.upload(self.product.id).data["data"]["image"]

        self.client.post(
            replace_image_url(self.product.id, self.second["id"]), {"image": uploaded_image()}, format="multipart"
        )

        images = self.client.get(my_product_url(self.product.id)).data["data"]["product"]["images"]
        self.assertEqual([image["id"] for image in images], [self.first["id"], self.second["id"], third["id"]])

    def test_invalid_replacement_keeps_current_image(self):
        for content in (b"\x89PNG\r\n\x1a\n" + b"\x00" * 64, image_bytes(size=(1200, 800))):
            with self.subTest(size=len(content)):
                response = self.client.post(
                    replace_image_url(self.product.id, self.first["id"]),
                    {"image": uploaded_image("photo.png", content)},
                    format="multipart",
                )

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("image", response.data["errors"])
                self.assertTrue(default_storage.exists(ProductImage.objects.get(pk=self.first["id"]).image))

    def test_other_sellers_cannot_change_images(self):
        self.authenticate(self.other_seller)

        patched = self.client.patch(
            my_image_url(self.product.id, self.second["id"]), {"is_primary": True}, format="json"
        )
        replaced = self.client.post(
            replace_image_url(self.product.id, self.second["id"]), {"image": uploaded_image()}, format="multipart"
        )

        self.assertEqual(patched.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(replaced.status_code, status.HTTP_404_NOT_FOUND)
