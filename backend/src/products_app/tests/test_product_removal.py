from django.core.files.storage import default_storage
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status

from src.cart_app.tests.helpers import CART_URL, put_in_cart
from src.inventory_app.models import Inventory
from src.orders_app.tests.helpers import OrderApiTestCase, order_url
from src.products_app.models import Product, ProductImage
from src.products_app.tests.helpers import (
    ADMIN_PRODUCTS_URL,
    MY_PRODUCTS_URL,
    PRODUCTS_URL,
    TemporaryMediaMixin,
    admin_product_url,
    create_product,
    default_variant,
    my_image_url,
    my_images_url,
    my_product_url,
    product_detail_url,
    uploaded_image,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import set_status


class ProductRemovalTests(TemporaryMediaMixin, OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.unused = create_product(self.shop, self.category, sku="UNUSED")
        Inventory.objects.create(product=self.unused, variant=default_variant(self.unused))

    def remove(self, product, user=None):
        self.authenticate(user or self.seller)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(my_product_url(product.id))

    def upload_image(self, product):
        self.authenticate(self.seller)
        response = self.client.post(my_images_url(product.id), {"image": uploaded_image()}, format="multipart")
        return ProductImage.objects.get(pk=response.data["data"]["image"]["id"])

    def test_product_without_history_is_deleted_with_its_images(self):
        image = self.upload_image(self.unused)

        response = self.remove(self.unused)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["result"], "DELETED")
        self.assertFalse(Product.objects.filter(pk=self.unused.pk).exists())
        self.assertFalse(default_storage.exists(image.image))

    def test_ordered_product_is_archived_and_order_is_unchanged(self):
        image = self.upload_image(self.saree)
        order = self.place((self.saree, 1))

        response = self.remove(self.saree)

        self.assertEqual(response.data["data"]["result"], "ARCHIVED")
        self.saree.refresh_from_db()
        self.assertTrue(self.saree.is_archived)
        self.assertFalse(self.saree.is_active)
        self.assertTrue(default_storage.exists(image.image))
        self.authenticate(self.customer)
        item = self.client.get(order_url(order.id)).data["data"]["order"]["shops"][0]["items"][0]
        self.assertEqual(item["product_name"], self.saree.name)

    def test_removing_image_used_by_an_order_keeps_the_file(self):
        image = self.upload_image(self.saree)
        self.place((self.saree, 1))
        self.authenticate(self.seller)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(my_image_url(self.saree.id, image.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(default_storage.exists(image.image))

    def test_archived_product_is_hidden_and_listed_separately(self):
        self.place((self.saree, 1))
        self.remove(self.saree)

        self.assertEqual(self.client.get(product_detail_url(self.saree.slug)).status_code, status.HTTP_404_NOT_FOUND)
        public_ids = [product["id"] for product in self.client.get(PRODUCTS_URL).data["data"]["results"]]
        self.assertNotIn(self.saree.id, public_ids)
        listed = [product["id"] for product in self.client.get(MY_PRODUCTS_URL).data["data"]["results"]]
        self.assertNotIn(self.saree.id, listed)
        archived = self.client.get(MY_PRODUCTS_URL, {"archived": "true"}).data["data"]["results"]
        self.assertEqual([product["id"] for product in archived], [self.saree.id])
        self.authenticate(self.admin)
        admin_archived = self.client.get(ADMIN_PRODUCTS_URL, {"archived": "true"}).data["data"]["results"]
        self.assertEqual([product["id"] for product in admin_archived], [self.saree.id])

    def test_archived_product_cannot_be_changed_until_restored(self):
        self.place((self.saree, 1))
        self.remove(self.saree)

        attempts = (
            self.client.patch(my_product_url(self.saree.id), {"name": "New"}, format="json"),
            self.client.post(my_product_url(self.saree.id, "activate")),
            self.client.delete(my_product_url(self.saree.id)),
            self.client.post(my_images_url(self.saree.id), {"image": uploaded_image()}, format="multipart"),
        )
        self.assertEqual([response.status_code for response in attempts], [status.HTTP_409_CONFLICT] * 4)
        self.authenticate(self.admin)
        activated = self.client.post(admin_product_url(self.saree.id, "activate"))
        self.assertEqual(activated.status_code, status.HTTP_409_CONFLICT)

    def test_restored_product_stays_inactive_until_activated(self):
        self.place((self.saree, 1))
        self.remove(self.saree)

        restored = self.client.post(my_product_url(self.saree.id, "restore"))
        again = self.client.post(my_product_url(self.saree.id, "restore"))
        activated = self.client.post(my_product_url(self.saree.id, "activate"))

        self.assertEqual(restored.status_code, status.HTTP_200_OK)
        self.assertFalse(restored.data["data"]["product"]["is_active"])
        self.assertIsNone(restored.data["data"]["product"]["archived_at"])
        self.assertEqual(again.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(activated.data["data"]["product"]["is_active"])

    def test_archived_product_in_a_cart_becomes_unavailable(self):
        self.place((self.saree, 1))
        put_in_cart(self.customer, self.saree, 1)
        self.remove(self.saree)
        self.authenticate(self.customer)

        cart = self.client.get(CART_URL).data["data"]["cart"]

        self.assertTrue(cart["has_issues"])
        self.assertEqual(cart["items"][0]["status"], "UNAVAILABLE")

    def test_only_the_owner_with_a_sellable_shop_can_remove(self):
        self.assertEqual(self.remove(self.unused, self.other_seller).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.remove(self.unused, self.customer).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.remove(self.unused, self.admin).status_code, status.HTTP_403_FORBIDDEN)
        set_status(self.shop, Shop.ApprovalStatus.SUSPENDED)
        self.assertEqual(self.remove(self.unused).status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Product.objects.filter(pk=self.unused.pk).exists())

    def test_archived_product_must_be_inactive_in_the_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Product.objects.filter(pk=self.unused.pk).update(archived_at=timezone.now())
