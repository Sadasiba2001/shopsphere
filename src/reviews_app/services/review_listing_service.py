from src.products_app.services.catalog_service import CatalogService
from src.reviews_app.repositories.review_repository import ReviewRepository
from src.shops_app.services.shop_service import ShopService


class ReviewListingService:

    def __init__(self, review_repository=ReviewRepository, catalog_service=None, shop_service=None):
        self._review_repository = review_repository
        self._catalog_service = catalog_service or CatalogService()
        self._shop_service = shop_service or ShopService()

    def list_product_reviews(self, product_slug):
        product = self._catalog_service.get_product(product_slug)
        return self._review_repository.list_visible_for_product(product.id)

    def list_shop_reviews(self, seller, filters):
        shop = self._shop_service.get_my_shop(seller)
        return self._review_repository.list_visible_for_shop(shop.id, filters)
