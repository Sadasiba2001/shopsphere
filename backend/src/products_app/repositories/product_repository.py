from functools import reduce
from operator import or_

from django.db.models import Avg, Count, Exists, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone

from src.common.catalog_cache import catalog_cache
from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.products_app.models import Product, ProductImage, ProductVariant
from src.products_app.repositories.category_repository import CategoryRepository
from src.products_app.repositories.product_variant_repository import ProductVariantRepository
from src.reviews_app.models import ProductReview
from src.shops_app.services.shop_status_policy import SELLABLE_STATUSES

ORDERINGS = {
    **DATE_ORDERINGS,
    "price": ("effective_price", "id"),
    "-price": ("-effective_price", "-id"),
    "name": ("name", "id"),
    "-name": ("-name", "-id"),
}


def _keyword_match(keyword):
    return (
        Q(name__icontains=keyword)
        | Q(short_description__icontains=keyword)
        | Q(description__icontains=keyword)
        | Q(brand__icontains=keyword)
        | Q(category__name__icontains=keyword)
    )


def _review_summary(aggregate):
    visible_reviews = ProductReview.objects.filter(
        product_id=OuterRef("pk"),
        is_active=True,
        deleted_at__isnull=True,
    )
    return Subquery(visible_reviews.order_by().values("product_id").annotate(summary=aggregate).values("summary"))


def _stocked_variants():
    return ProductVariant.objects.filter(
        product_id=OuterRef("pk"),
        is_active=True,
        inventory__available_quantity__gt=0,
    )


def _primary_image(field_name):
    primary = ProductImage.objects.filter(product_id=OuterRef("pk"), is_primary=True)
    return Subquery(primary.values(field_name)[:1])


class ProductRepository:

    @staticmethod
    def create(shop, slug, **fields):
        return Product.objects.create(shop=shop, slug=slug, **fields)

    @staticmethod
    def slug_exists(slug):
        return Product.objects.filter(slug=slug).exists()

    @staticmethod
    def sku_in_use(shop_id, sku, exclude_product_id=None):
        return Product.objects.filter(shop_id=shop_id, sku=sku).exclude(pk=exclude_product_id).exists()

    @classmethod
    def get_for_shop(cls, product_id, shop_id):
        return cls._base_queryset().filter(pk=product_id, shop_id=shop_id).first()

    @classmethod
    def get_by_id(cls, product_id):
        return cls._base_queryset().filter(pk=product_id).first()

    @classmethod
    def get_visible_by_slug(cls, slug):
        return cls._visible_queryset().filter(slug=slug).first()

    @classmethod
    def get_visible_by_id(cls, product_id):
        return cls._visible_queryset().filter(pk=product_id).first()

    @classmethod
    def visible_ids(cls, product_ids):
        return set(cls._visible_queryset().filter(pk__in=product_ids).values_list("id", flat=True))

    @classmethod
    def list_visible(cls, filters):
        return cls._filtered(cls._visible_queryset(), filters)

    @classmethod
    def list_visible_cards(cls, filters):
        return cls._filtered(cls._visible(cls._card_queryset()), filters)

    @classmethod
    def list_for_shop(cls, shop_id, filters):
        return cls._filtered(cls._base_queryset().filter(shop_id=shop_id), filters)

    @classmethod
    def list_all(cls, filters):
        return cls._filtered(cls._base_queryset(), filters)

    @staticmethod
    def update_fields(product, changes):
        for field_name, value in changes.items():
            setattr(product, field_name, value)
        product.save(update_fields=[*changes, "updated_at"])
        return product

    @staticmethod
    def set_active(product_id, is_active):
        Product.objects.filter(pk=product_id).update(is_active=is_active, updated_at=timezone.now())
        catalog_cache.invalidate()

    @staticmethod
    def lock(product_id):
        return Product.objects.select_for_update().filter(pk=product_id).first()

    @staticmethod
    def archive(product_id):
        now = timezone.now()
        Product.objects.filter(pk=product_id).update(is_active=False, archived_at=now, updated_at=now)
        catalog_cache.invalidate()

    @staticmethod
    def archive_all_for_shop(shop_id):
        now = timezone.now()
        Product.objects.filter(shop_id=shop_id, archived_at__isnull=True).update(
            is_active=False,
            archived_at=now,
            updated_at=now,
        )
        catalog_cache.invalidate()

    @staticmethod
    def count_in_categories(category_ids):
        return Product.objects.filter(category__in=category_ids).count()

    @staticmethod
    def labels_in_category(category_id, limit):
        products = Product.objects.filter(category_id=category_id).select_related("shop").order_by("name", "id")
        return [f"{product.name} ({product.sku}, {product.shop.name})" for product in products[:limit]]

    @staticmethod
    def move_to_category(source_id, target_id, product_ids=None):
        products = Product.objects.filter(category_id=source_id)
        if product_ids is not None:
            products = products.filter(pk__in=product_ids)
        moved = products.update(category_id=target_id, updated_at=timezone.now())
        catalog_cache.invalidate()
        return moved

    @staticmethod
    def restore(product_id):
        Product.objects.filter(pk=product_id).update(archived_at=None, updated_at=timezone.now())
        catalog_cache.invalidate()

    @staticmethod
    def delete(product):
        product.delete()

    @staticmethod
    def _base_queryset():
        return (
            Product.objects.select_related("shop", "category__parent__parent")
            .prefetch_related("images", ProductVariantRepository.prefetch())
            .annotate(
                effective_price=Coalesce("discount_price", "price"),
                average_rating=_review_summary(Avg("rating")),
                review_count=Coalesce(_review_summary(Count("id")), 0),
            )
        )

    @staticmethod
    def _card_queryset():
        return Product.objects.select_related("shop", "category__parent__parent").annotate(
            effective_price=Coalesce("discount_price", "price"),
            average_rating=_review_summary(Avg("rating")),
            review_count=Coalesce(_review_summary(Count("id")), 0),
            has_stock=Exists(_stocked_variants()),
            primary_image=_primary_image("image"),
            primary_thumbnail=_primary_image("thumbnail"),
        )

    @classmethod
    def _visible_queryset(cls):
        return cls._visible(cls._base_queryset())

    @staticmethod
    def _visible(products):
        return products.filter(
            Q(category__isnull=True) | Q(category__in=CategoryRepository.visible()),
            is_active=True,
            shop__approval_status__in=SELLABLE_STATUSES,
            shop__owner__is_active=True,
        )

    @staticmethod
    def _filtered(products, filters):
        search = filters.get("search")
        if search:
            products = products.filter(
                Q(name__icontains=search)
                | Q(short_description__icontains=search)
                | Q(description__icontains=search)
                | Q(brand__icontains=search)
                | Q(sku__iexact=search)
            )
        keywords = filters.get("keywords")
        if keywords:
            products = products.filter(reduce(or_, (_keyword_match(keyword) for keyword in keywords)))
        if filters.get("category") is not None:
            products = products.filter(category__in=CategoryRepository.with_descendants([filters["category"]]))
        if filters.get("category_slug"):
            products = products.filter(category__slug=filters["category_slug"])
        if filters.get("shop") is not None:
            products = products.filter(shop_id=filters["shop"])
        if filters.get("brand"):
            products = products.filter(brand__iexact=filters["brand"])
        if filters.get("is_active") is not None:
            products = products.filter(is_active=filters["is_active"])
        if filters.get("archived") is not None:
            products = products.filter(archived_at__isnull=not filters["archived"])
        if filters.get("in_stock") is not None:
            stocked_variants = _stocked_variants()
            products = products.filter(Exists(stocked_variants) if filters["in_stock"] else ~Exists(stocked_variants))
        if filters.get("min_price") is not None:
            products = products.filter(effective_price__gte=filters["min_price"])
        if filters.get("max_price") is not None:
            products = products.filter(effective_price__lte=filters["max_price"])
        return apply_ordering(products, ORDERINGS, filters.get("ordering"))
