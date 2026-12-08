from pathlib import Path
from unittest import mock

from rest_framework import status

from src.products_app.models import ProductImage
from src.products_app.services import product_image_service
from src.products_app.tests.helpers import (
    JPEG_BYTES,
    ProductApiTestCase,
    TemporaryMediaMixin,
    create_product,
    my_image_url,
    my_images_url,
    my_product_url,
    product_detail_url,
    uploaded_image,
)
from src.products_app.validators import MAX_IMAGE_SIZE_BYTES
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class ProductImageTests(TemporaryMediaMixin, ProductApiTestCase):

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

    def test_first_valid_upload_becomes_main_image(self):
        self.authenticate(self.seller)

        response = self.upload(self.product.id, alt_text="Front view")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        image_data = response.data["data"]["image"]
        self.assertTrue(image_data["is_primary"])
        self.assertTrue(image_data["image"].startswith("http://testserver/media/products/"))
        stored = ProductImage.objects.get()
        self.assertTrue(Path(stored.image.path).is_file())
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

    def test_invalid_file_types_are_rejected(self):
        self.authenticate(self.seller)
        cases = (
            uploaded_image("notes.txt", b"plain text", "text/plain"),
            uploaded_image("fake.png", b"<?php echo 'x'; ?>", "image/png"),
            uploaded_image("script.svg", b"<svg onload=alert(1)>", "image/svg+xml"),
        )
        for image in cases:
            with self.subTest(name=image.name):
                response = self.upload(self.product.id, image)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("image", response.data["errors"])
        self.assertFalse(ProductImage.objects.exists())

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
        stored_path = Path(ProductImage.objects.get(pk=first["id"]).image.path)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(my_image_url(self.product.id, first["id"]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ProductImage.objects.filter(pk=first["id"]).exists())
        self.assertTrue(ProductImage.objects.get(pk=second["id"]).is_primary)
        self.assertFalse(stored_path.exists())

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
