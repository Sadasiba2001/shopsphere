import shutil
import tempfile
from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from src.products_app.models import Category, Product, ProductVariant
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import ShopApiTestCase, create_seller, create_shop

PRODUCTS_URL = reverse("products:collection")
SEARCH_URL = reverse("products:search")
MY_PRODUCTS_URL = reverse("products:my-list")
ADMIN_PRODUCTS_URL = reverse("products:admin-list")
CATEGORIES_URL = reverse("categories:list")
ADMIN_CATEGORIES_URL = reverse("categories:admin-collection")
ADMIN_CATEGORY_TREE_URL = reverse("categories:admin-tree")

VARIANT_ID_OFFSET = 1000

IMAGE_DIMENSION_SETTINGS = {
    "PRODUCT_IMAGE_MIN_DIMENSION": 600,
    "PRODUCT_IMAGE_MAX_DIMENSION": 1200,
    "PRODUCT_IMAGE_THUMBNAIL_DIMENSION": 400,
}


def image_bytes(image_format="PNG", size=(600, 600), mode="RGB", color="navy", **options):
    buffer = BytesIO()
    Image.new(mode, size, color).save(buffer, format=image_format, **options)
    return buffer.getvalue()


PNG_BYTES = image_bytes("PNG")
JPEG_BYTES = image_bytes("JPEG")


def my_product_url(product_id, action=None):
    name = "products:my-detail" if action is None else f"products:my-{action}"
    return reverse(name, args=[product_id])


def admin_product_url(product_id, action=None):
    name = "products:admin-detail" if action is None else f"products:admin-{action}"
    return reverse(name, args=[product_id])


def product_detail_url(slug):
    return reverse("products:detail", args=[slug])


def my_images_url(product_id):
    return reverse("products:my-images", args=[product_id])


def my_image_url(product_id, image_id):
    return reverse("products:my-image-detail", args=[product_id, image_id])


def replace_image_url(product_id, image_id):
    return reverse("products:my-image-replace", args=[product_id, image_id])


def category_products_url(slug):
    return reverse("categories:products", args=[slug])


def admin_category_url(category_id):
    return reverse("categories:admin-detail", args=[category_id])


def admin_category_products_move_url(category_id):
    return reverse("categories:admin-move-products", args=[category_id])


def category_detail_url(slug):
    return reverse("categories:detail", args=[slug])


def create_category(name="Sarees", is_active=True, parent=None, slug=None):
    return Category.objects.create(
        name=name,
        slug=slug or name.lower().replace(" ", "-"),
        is_active=is_active,
        parent=parent,
    )


def create_product(shop, category, sku="SKU-1", **overrides):
    fields = {
        "name": f"Product {sku}",
        "slug": f"product-{sku.lower()}",
        "price": Decimal("1000.00"),
        **overrides,
    }
    product = Product.objects.create(shop=shop, category=category, sku=sku, **fields)
    ProductVariant.objects.create(id=product.id + VARIANT_ID_OFFSET, product=product)
    return product


def default_variant(product):
    return product.variants.get(size="", color="")


def product_payload(category, **overrides):
    return {
        "category": category.id,
        "name": "Cotton Saree",
        "short_description": "Handwoven cotton saree",
        "description": "Soft handwoven cotton saree from Pune.",
        "sku": "cs-001",
        "price": "1500.00",
        "discount_price": "1200.00",
        "brand": "Asha",
        **overrides,
    }


def uploaded_image(name="photo.png", content=PNG_BYTES, content_type="image/png"):
    return SimpleUploadedFile(name, content, content_type=content_type)


class ProductApiTestCase(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller, Shop.ApprovalStatus.APPROVED)
        self.other_seller = create_seller(email="other.seller@example.com")
        self.other_shop = create_shop(self.other_seller, Shop.ApprovalStatus.APPROVED, name="Other Shop")
        self.category = create_category()


class TemporaryMediaMixin:

    def setUp(self):
        super().setUp()
        self.media_root = tempfile.mkdtemp()
        media_override = override_settings(MEDIA_ROOT=self.media_root, **IMAGE_DIMENSION_SETTINGS)
        media_override.enable()
        self.addCleanup(media_override.disable)
        self.addCleanup(shutil.rmtree, self.media_root, True)
