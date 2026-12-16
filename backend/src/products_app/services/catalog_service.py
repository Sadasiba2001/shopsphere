from src.products_app.exceptions import ProductNotFound
from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.category_service import CategoryService
from src.shops_app.services.shop_service import ShopService


class CatalogService:

    def __init__(self, product_repository=ProductRepository, category_service=None, shop_service=None):
        self._product_repository = product_repository
        self._category_service = category_service or CategoryService()
        self._shop_service = shop_service or ShopService()

    def list_products(self, filters):
        return self._product_repository.list_visible(filters)

    def list_product_cards(self, filters):
        return self._product_repository.list_visible_cards(filters)

    def get_product(self, slug):
        product = self._product_repository.get_visible_by_slug(slug)
        if product is None:
            raise ProductNotFound()
        return product

    def list_category_products(self, category_slug, filters):
        category = self._category_service.get_visible_category_by_slug(category_slug)
        return self.list_product_cards({**filters, "category": category.id})

    def list_shop_products(self, shop_slug, filters):
        shop = self._shop_service.get_sellable_shop_by_slug(shop_slug)
        return self.list_product_cards({**filters, "shop": shop.id})
