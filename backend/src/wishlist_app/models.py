from django.conf import settings
from django.db import models

from src.products_app.models import Product


class WishlistItem(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="wishlist_items")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["customer", "product"], name="wishlist_unique_customer_product"),
        ]

    def __str__(self):
        return f"Product {self.product_id} in wishlist of customer {self.customer_id}"
