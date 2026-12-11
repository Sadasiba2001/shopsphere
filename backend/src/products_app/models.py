from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower

from src.products_app.option_choices import option_label
from src.shops_app.models import Shop

MAX_CATEGORY_LEVEL = 3


class Category(models.Model):
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="children",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110, unique=True, editable=False)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                condition=Q(parent__isnull=True),
                name="category_main_name_ci_unique",
            ),
            models.UniqueConstraint("parent", Lower("name"), name="category_child_name_ci_unique"),
            models.CheckConstraint(
                condition=Q(parent__isnull=True) | ~Q(parent=F("id")),
                name="category_not_own_parent",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def lineage(self):
        categories = [self]
        while categories[0].parent is not None and len(categories) < MAX_CATEGORY_LEVEL:
            categories.insert(0, categories[0].parent)
        return categories

    @property
    def path_label(self):
        return " › ".join(category.name for category in self.lineage)

    @property
    def level(self):
        return len(self.lineage)

    @property
    def is_visible(self):
        return all(category.is_active for category in self.lineage)


class Product(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT, related_name="products")
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        related_name="products",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, editable=False)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    sku = models.CharField(max_length=64)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["shop", "sku"], name="product_sku_unique_per_shop"),
            models.CheckConstraint(condition=Q(price__gt=0), name="product_price_positive"),
            models.CheckConstraint(
                condition=Q(discount_price__isnull=True)
                | (Q(discount_price__gt=0) & Q(discount_price__lt=F("price"))),
                name="product_discount_below_price",
            ),
            models.CheckConstraint(
                condition=Q(archived_at__isnull=True) | Q(is_active=False),
                name="product_archived_is_inactive",
            ),
        ]
        indexes = [
            models.Index(fields=["is_active", "-created_at"], name="product_active_created_idx"),
            models.Index(fields=["shop", "is_active"], name="product_shop_active_idx"),
            models.Index(fields=["category", "is_active"], name="product_category_active_idx"),
            models.Index(fields=["brand"], name="product_brand_idx"),
            models.Index(fields=["price"], name="product_price_idx"),
        ]

    def __str__(self):
        return self.name

    @property
    def is_archived(self):
        return self.archived_at is not None

    def image_for(self, color=""):
        images = list(self.images.all())
        color_image = next((image for image in images if color and image.color == color), None)
        return color_image or next((image for image in images if image.is_primary), None)


class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    size = models.CharField(max_length=20, blank=True)
    color = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["product", "size", "color"], name="product_variant_option_unique"),
        ]

    def __str__(self):
        return f"Product {self.product_id} ({self.label or 'default'})"

    @property
    def is_default(self):
        return not self.size and not self.color

    @property
    def label(self):
        return option_label(self.color, self.size)


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.CharField(max_length=255)
    image_public_id = models.CharField(max_length=255, blank=True)
    thumbnail = models.CharField(max_length=255, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    color = models.CharField(max_length=30, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product"],
                condition=Q(is_primary=True),
                name="product_single_primary_image",
            ),
        ]

    def __str__(self):
        return f"Image {self.pk} of product {self.product_id}"
