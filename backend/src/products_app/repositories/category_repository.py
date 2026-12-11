from collections import defaultdict

from django.db.models import Exists, F, Func, IntegerField, OuterRef, Q, Subquery
from django.db.models.functions import Lower

from src.products_app.models import Category, Product
from src.shops_app.services.shop_status_policy import SELLABLE_STATUSES

# A product is "available" when it is active and its shop is allowed to sell.
# (Customers also need the category itself to be active; that is shown separately as the category status.)
AVAILABLE_PRODUCT_FILTER = {"is_active": True, "shop__approval_status__in": SELLABLE_STATUSES}

LEVEL_FILTERS = {
    1: Q(parent__isnull=True),
    2: Q(parent__isnull=False, parent__parent__isnull=True),
    3: Q(parent__parent__isnull=False),
}


def _count(queryset):
    counted = queryset.order_by().annotate(total=Func(F("pk"), function="COUNT")).values("total")
    return Subquery(counted, output_field=IntegerField())


def _family(category_id):
    return Category.objects.filter(Q(pk=category_id) | Q(parent=category_id) | Q(parent__parent=category_id))


class CategoryRepository:

    @classmethod
    def with_counts(cls, categories):
        products = Product.objects.filter(category__in=_family(OuterRef(OuterRef("pk"))))
        return categories.annotate(
            child_count=_count(Category.objects.filter(parent=OuterRef("pk"))),
            product_count=_count(products),
            available_product_count=_count(products.filter(**AVAILABLE_PRODUCT_FILTER)),
        )

    @staticmethod
    def names_in_use(names):
        lowered = {name.lower() for name in names}
        return list(
            Category.objects.annotate(name_lower=Lower("name"))
            .filter(name_lower__in=lowered)
            .values_list("parent_id", "name")
        )

    @staticmethod
    def create(slug, **fields):
        return Category.objects.create(slug=slug, **fields)

    @staticmethod
    def slug_exists(slug):
        return Category.objects.filter(slug=slug).exists()

    @staticmethod
    def name_in_use(name, parent_id, exclude_category_id=None):
        return (
            Category.objects.filter(name__iexact=name, parent_id=parent_id).exclude(pk=exclude_category_id).exists()
        )

    @classmethod
    def get_by_id(cls, category_id):
        return cls._base_queryset().filter(pk=category_id).first()

    @classmethod
    def get_with_counts(cls, category_id):
        return cls.with_counts(cls._base_queryset()).filter(pk=category_id).first()

    @classmethod
    def get_visible_by_slug(cls, slug):
        return cls.list_visible().filter(slug=slug).first()

    @classmethod
    def lock(cls, category_id):
        Category.objects.select_for_update().filter(pk=category_id).first()
        return cls.get_by_id(category_id)

    @staticmethod
    def lock_hierarchy():
        list(Category.objects.select_for_update().order_by("pk").values_list("pk", flat=True))

    @staticmethod
    def visible():
        return Category.objects.filter(
            Q(parent__isnull=True) | Q(parent__is_active=True),
            Q(parent__parent__isnull=True) | Q(parent__parent__is_active=True),
            is_active=True,
        )

    @staticmethod
    def with_descendants(category_ids):
        return Category.objects.filter(
            Q(pk__in=category_ids) | Q(parent__in=category_ids) | Q(parent__parent__in=category_ids)
        )

    @classmethod
    def list_visible(cls, filters=None):
        filters = filters or {}
        categories = (
            cls.visible()
            .select_related("parent__parent")
            .annotate(has_children=Exists(Category.objects.filter(parent=OuterRef("pk"))))
        )
        if filters.get("level") is not None:
            categories = categories.filter(LEVEL_FILTERS[filters["level"]])
        if filters.get("parent") is not None:
            categories = categories.filter(parent_id=filters["parent"])
        if filters.get("is_leaf") is not None:
            categories = categories.filter(has_children=not filters["is_leaf"])
        return categories

    @classmethod
    def list_all(cls, filters=None):
        filters = filters or {}
        categories = cls._base_queryset()
        if filters.get("search"):
            categories = categories.filter(Q(name__icontains=filters["search"]) | Q(slug__icontains=filters["search"]))
        if filters.get("is_active") is not None:
            categories = categories.filter(is_active=filters["is_active"])
        if filters.get("level") is not None:
            categories = categories.filter(LEVEL_FILTERS[filters["level"]])
        if filters.get("parent") is not None:
            categories = categories.filter(parent_id=filters["parent"])
        return cls.with_counts(categories)

    @staticmethod
    def child_count(category_id):
        return Category.objects.filter(parent_id=category_id).count()

    @staticmethod
    def descendants(category_id):
        return list(Category.objects.filter(Q(parent=category_id) | Q(parent__parent=category_id)))

    @classmethod
    def list_by_ids(cls, category_ids):
        return list(cls._base_queryset().filter(pk__in=category_ids))

    @staticmethod
    def child_names_outside(category_ids):
        children = Category.objects.filter(parent__in=category_ids).exclude(pk__in=category_ids)
        names = defaultdict(list)
        for parent_id, name in children.order_by("name", "id").values_list("parent_id", "name"):
            names[parent_id].append(name)
        return names

    @staticmethod
    def coupon_codes(category_ids):
        coupons = Category.objects.filter(pk__in=category_ids, coupons__isnull=False)
        codes = defaultdict(list)
        for category_id, code in coupons.order_by("coupons__code").values_list("pk", "coupons__code"):
            codes[category_id].append(code)
        return codes

    @staticmethod
    def update_fields(category, changes):
        for field_name, value in changes.items():
            setattr(category, field_name, value)
        category.save(update_fields=[*changes, "updated_at"])
        return category

    @staticmethod
    def delete_all(categories):
        ids_by_level = defaultdict(list)
        for category in categories:
            ids_by_level[category.level].append(category.id)
        for level in sorted(ids_by_level, reverse=True):
            Category.objects.filter(pk__in=ids_by_level[level]).delete()

    @staticmethod
    def _base_queryset():
        return Category.objects.select_related("parent__parent")
