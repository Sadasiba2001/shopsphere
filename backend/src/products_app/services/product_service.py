from django.db import IntegrityError, transaction

from src.common.slugs import generate_unique_slug
from src.products_app.exceptions import InvalidDiscountPrice, ProductArchived, ProductNotFound, SkuInUse
from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.category_service import CategoryService
from src.products_app.services.product_variant_service import ProductVariantService
from src.shops_app.services.shop_service import ShopService

SLUG_BASE_MAX_LENGTH = 200
DEFAULT_SLUG_BASE = "product"
RESERVED_SLUGS = frozenset({"my", "search", "admin", "option-choices"})


def ensure_valid_pricing(price, discount_price):
    if discount_price is not None and discount_price >= price:
        raise InvalidDiscountPrice()


class ProductService:

    def __init__(
        self,
        product_repository=ProductRepository,
        shop_service=None,
        category_service=None,
        variant_service=None,
    ):
        self._product_repository = product_repository
        self._shop_service = shop_service or ShopService()
        self._category_service = category_service or CategoryService()
        self._variant_service = variant_service or ProductVariantService()

    def create_product(self, owner, data):
        shop = self._shop_service.get_sellable_shop(owner)
        fields = dict(data)
        initial_quantity = fields.pop("initial_quantity", 0)
        options = fields.pop("options", [])
        ensure_valid_pricing(fields["price"], fields.get("discount_price"))
        self._ensure_sku_available(shop.id, fields["sku"])
        slug = generate_unique_slug(
            fields["name"],
            self._product_repository.slug_exists,
            SLUG_BASE_MAX_LENGTH,
            DEFAULT_SLUG_BASE,
            RESERVED_SLUGS,
        )
        try:
            with transaction.atomic():
                fields["category"] = self._category_service.lock_selectable_category(fields["category"])
                product = self._product_repository.create(shop=shop, slug=slug, **fields)
                self._variant_service.create_default(product.id, 0 if options else initial_quantity, owner)
                if options:
                    self._variant_service.add(product.id, options, owner)
        except IntegrityError:
            self._ensure_sku_available(shop.id, fields["sku"])
            raise
        return self._product_repository.get_by_id(product.id)

    def list_my_products(self, owner, filters):
        shop = self._shop_service.get_my_shop(owner)
        return self._product_repository.list_for_shop(shop.id, filters)

    def get_my_product(self, owner, product_id):
        shop = self._shop_service.get_my_shop(owner)
        return self._get_shop_product(shop.id, product_id)

    def get_my_manageable_product(self, owner, product_id):
        shop = self._shop_service.get_sellable_shop(owner)
        product = self._get_shop_product(shop.id, product_id)
        if product.is_archived:
            raise ProductArchived()
        return product

    def ensure_can_manage(self, owner):
        self._shop_service.get_sellable_shop(owner)

    def update_my_product(self, owner, product_id, changes):
        product = self.get_my_manageable_product(owner, product_id)
        fields = dict(changes)
        if "category" in fields and fields["category"] == product.category_id:
            del fields["category"]
        ensure_valid_pricing(
            fields.get("price", product.price),
            fields.get("discount_price", product.discount_price),
        )
        if "sku" in fields:
            self._ensure_sku_available(product.shop_id, fields["sku"], product.id)
        try:
            with transaction.atomic():
                if "category" in fields:
                    fields["category"] = self._category_service.lock_selectable_category(fields["category"])
                self._product_repository.update_fields(product, fields)
        except IntegrityError:
            self._ensure_sku_available(product.shop_id, fields.get("sku"), product.id)
            raise
        return self._product_repository.get_by_id(product.id)

    def set_my_product_active(self, owner, product_id, is_active):
        product = self.get_my_manageable_product(owner, product_id)
        self._product_repository.set_active(product.id, is_active)
        return self._product_repository.get_by_id(product.id)

    def _get_shop_product(self, shop_id, product_id):
        product = self._product_repository.get_for_shop(product_id, shop_id)
        if product is None:
            raise ProductNotFound()
        return product

    def _ensure_sku_available(self, shop_id, sku, exclude_product_id=None):
        if sku and self._product_repository.sku_in_use(shop_id, sku, exclude_product_id):
            raise SkuInUse()
