from django.db.models import Q
from django.utils import timezone

from src.common.catalog_cache import catalog_cache
from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.reviews_app.models import ProductReview, ReviewModeration

ORDERINGS = {
    **DATE_ORDERINGS,
    "rating": ("rating", "-created_at", "-id"),
    "-rating": ("-rating", "-created_at", "-id"),
}


class ReviewRepository:

    @staticmethod
    def create(**fields):
        return ProductReview.objects.create(**fields)

    @staticmethod
    def find_including_deleted(customer_id, product_id):
        return ProductReview.objects.filter(customer_id=customer_id, product_id=product_id).first()

    @staticmethod
    def restore_if_deleted(review_id, **fields):
        now = timezone.now()
        restored = ProductReview.objects.filter(pk=review_id, deleted_at__isnull=False).update(
            deleted_at=None,
            created_at=now,
            updated_at=now,
            **fields,
        )
        if restored:
            catalog_cache.invalidate()
        return restored

    @staticmethod
    def update_fields(review, changes):
        for field_name, value in changes.items():
            setattr(review, field_name, value)
        review.save(update_fields=[*changes, "updated_at"])
        return review

    @staticmethod
    def mark_deleted(review_id):
        now = timezone.now()
        ProductReview.objects.filter(pk=review_id).update(deleted_at=now, updated_at=now)
        catalog_cache.invalidate()

    @staticmethod
    def erase_deleted_content(customer_id):
        ProductReview.objects.filter(customer_id=customer_id, deleted_at__isnull=False).update(
            title="",
            comment="",
            updated_at=timezone.now(),
        )

    @staticmethod
    def set_active_if_changed(review_id, is_active):
        changed = ProductReview.objects.filter(pk=review_id, is_active=not is_active).update(
            is_active=is_active,
            updated_at=timezone.now(),
        )
        if changed:
            catalog_cache.invalidate()
        return changed

    @staticmethod
    def add_moderation(**fields):
        return ReviewModeration.objects.create(**fields)

    @classmethod
    def get_for_customer(cls, review_id, customer_id):
        return cls._existing().filter(pk=review_id, customer_id=customer_id).first()

    @classmethod
    def get_for_product(cls, customer_id, product_id):
        return cls._existing().filter(customer_id=customer_id, product_id=product_id).first()

    @classmethod
    def get_by_id(cls, review_id):
        return cls._existing().prefetch_related("moderations__moderated_by").filter(pk=review_id).first()

    @classmethod
    def list_for_customer(cls, customer_id):
        return cls._existing().filter(customer_id=customer_id)

    @classmethod
    def list_visible_for_product(cls, product_id):
        return cls._existing().filter(product_id=product_id, is_active=True)

    @classmethod
    def list_visible_for_shop(cls, shop_id, filters):
        return cls._filtered(cls._existing().filter(product__shop_id=shop_id, is_active=True), filters)

    @classmethod
    def list_all(cls, filters):
        return cls._filtered(cls._existing().prefetch_related("moderations__moderated_by"), filters)

    @staticmethod
    def _existing():
        return ProductReview.objects.select_related("product__shop", "customer").filter(deleted_at__isnull=True)

    @staticmethod
    def _filtered(reviews, filters):
        search = filters.get("search")
        if search:
            reviews = reviews.filter(
                Q(title__icontains=search) | Q(comment__icontains=search) | Q(product__name__icontains=search)
            )
        if filters.get("product") is not None:
            reviews = reviews.filter(product_id=filters["product"])
        if filters.get("rating") is not None:
            reviews = reviews.filter(rating=filters["rating"])
        if filters.get("is_active") is not None:
            reviews = reviews.filter(is_active=filters["is_active"])
        return apply_ordering(reviews, ORDERINGS, filters.get("ordering"))
