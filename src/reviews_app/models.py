from django.conf import settings
from django.db import models
from django.db.models import Q

from src.products_app.models import Product

MIN_RATING = 1
MAX_RATING = 5


class ProductReview(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="product_reviews")
    rating = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=120, blank=True)
    comment = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["product", "customer"], name="review_unique_per_product_customer"),
            models.CheckConstraint(
                condition=Q(rating__gte=MIN_RATING) & Q(rating__lte=MAX_RATING),
                name="review_rating_in_range",
            ),
        ]
        indexes = [
            models.Index(fields=["product", "is_active", "-created_at"], name="review_product_active_idx"),
        ]

    def __str__(self):
        return f"{self.rating}/{MAX_RATING} for product {self.product_id}"


class ReviewModeration(models.Model):
    review = models.ForeignKey(ProductReview, on_delete=models.CASCADE, related_name="moderations")
    is_active = models.BooleanField()
    reason = models.CharField(max_length=500, blank=True)
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review_moderations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(is_active=True) | ~Q(reason=""),
                name="review_deactivation_requires_reason",
            ),
        ]

    def __str__(self):
        return f"Review {self.review_id} {'activated' if self.is_active else 'deactivated'}"
