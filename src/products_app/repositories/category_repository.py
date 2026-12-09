from django.db.models import Count, Q
from django.db.models.functions import Lower

from src.products_app.models import Category
from src.shops_app.services.shop_status_policy import SELLABLE_STATUSES

# A product is "available" when it is active and its shop is allowed to sell.
# (Customers also need the category itself to be active; that is shown separately as the category status.)
AVAILABLE_PRODUCT_FILTER = {"is_active": True, "shop__approval_status__in": SELLABLE_STATUSES}


class CategoryRepository:

    @staticmethod
    def with_product_counts(categories):
        available = Q(**{f"products__{lookup}": value for lookup, value in AVAILABLE_PRODUCT_FILTER.items()})
        # Aggregating drops the model's default ordering, so reapply it to keep pagination stable.
        return categories.annotate(
            product_count=Count("products"),
            available_product_count=Count("products", filter=available),
        ).order_by(*Category._meta.ordering)

    @staticmethod
    def product_counts(category):
        return category.products.count(), category.products.filter(**AVAILABLE_PRODUCT_FILTER).count()

    @staticmethod
    def names_in_use(names):
        lowered = {name.lower() for name in names}
        return list(
            Category.objects.annotate(name_lower=Lower("name"))
            .filter(name_lower__in=lowered)
            .values_list("name", flat=True)
        )

    @staticmethod
    def create(slug, **fields):
        return Category.objects.create(slug=slug, **fields)

    @staticmethod
    def slug_exists(slug):
        return Category.objects.filter(slug=slug).exists()

    @staticmethod
    def name_in_use(name, exclude_category_id=None):
        return Category.objects.filter(name__iexact=name).exclude(pk=exclude_category_id).exists()

    @staticmethod
    def get_by_id(category_id):
        return Category.objects.filter(pk=category_id).first()

    @staticmethod
    def get_active_by_id(category_id):
        return Category.objects.filter(pk=category_id, is_active=True).first()

    @staticmethod
    def get_active_by_slug(slug):
        return Category.objects.filter(slug=slug, is_active=True).first()

    @staticmethod
    def list(is_active=None):
        categories = Category.objects.all()
        if is_active is not None:
            categories = categories.filter(is_active=is_active)
        return categories

    @staticmethod
    def update_fields(category, changes):
        for field_name, value in changes.items():
            setattr(category, field_name, value)
        category.save(update_fields=[*changes, "updated_at"])
        return category
