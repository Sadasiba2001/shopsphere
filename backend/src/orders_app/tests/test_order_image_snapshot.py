from rest_framework import status

from src.common.tests.cloudinary_helpers import MockCloudinaryMixin, cloudinary_url
from src.orders_app.tests.helpers import OrderApiTestCase, order_url
from src.products_app.models import ProductImage
from src.products_app.tests.helpers import my_image_url

PUBLIC_ID = "shopsphere/products/saree"


class OrderImageSnapshotTests(MockCloudinaryMixin, OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.image = ProductImage.objects.create(
            product=self.saree,
            image=cloudinary_url(PUBLIC_ID),
            image_public_id=PUBLIC_ID,
            is_primary=True,
        )
        self.order = self.place((self.saree, 1))

    def test_order_item_stores_cloudinary_url_snapshot(self):
        item = self.item_of(self.order, self.saree)

        self.assertEqual(item.product_image, cloudinary_url(PUBLIC_ID))

    def test_removing_product_image_keeps_historical_order_image(self):
        self.authenticate(self.seller)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(my_image_url(self.saree.id, self.image.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.cloudinary.destroy.assert_not_called()
        self.authenticate(self.customer)
        order = self.client.get(order_url(self.order.id)).data["data"]["order"]
        item = order["shops"][0]["items"][0]
        self.assertEqual(item["product_image"], cloudinary_url(PUBLIC_ID))
