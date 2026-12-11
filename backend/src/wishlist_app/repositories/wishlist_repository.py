from django.db.models import Exists, OuterRef

from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.repositories.product_variant_repository import ProductVariantRepository
from src.wishlist_app.models import WishlistItem


class WishlistRepository:

    @staticmethod
    def add(customer_id, product_id):
        return WishlistItem.objects.get_or_create(customer_id=customer_id, product_id=product_id)

    @staticmethod
    def remove(customer_id, product_id):
        deleted_rows, _ = WishlistItem.objects.filter(customer_id=customer_id, product_id=product_id).delete()
        return deleted_rows > 0

    @staticmethod
    def delete_all_for_customer(customer_id):
        WishlistItem.objects.filter(customer_id=customer_id).delete()

    @staticmethod
    def product_ids(customer_id):
        return list(WishlistItem.objects.filter(customer_id=customer_id).values_list("product_id", flat=True))

    @classmethod
    def get(cls, customer_id, product_id):
        return cls.list_for_customer(customer_id).get(product_id=product_id)

    @staticmethod
    def list_for_customer(customer_id):
        visible_products = ProductRepository.list_visible({}).filter(pk=OuterRef("product_id"))
        return (
            WishlistItem.objects.filter(customer_id=customer_id)
            .select_related("product__shop")
            .prefetch_related("product__images", ProductVariantRepository.prefetch("product__variants"))
            .annotate(is_available=Exists(visible_products))
        )
