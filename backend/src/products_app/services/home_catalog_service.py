from dataclasses import dataclass

from src.products_app.services.catalog_service import CatalogService
from src.products_app.services.category_service import CategoryService

MAIN_CATEGORY_LEVEL = 1
FEATURED_CATEGORY_LIMIT = 3
NEW_ARRIVALS_LIMIT = 8
CATEGORY_SHELF_LIMIT = 4
NEWEST = "newest"


@dataclass(frozen=True)
class CategoryShelf:
    category: object
    products: list


@dataclass(frozen=True)
class HomeCatalog:
    categories: list
    new_arrivals: list
    category_shelves: list


class HomeCatalogService:

    def __init__(self, catalog_service=None, category_service=None):
        self._catalog_service = catalog_service or CatalogService()
        self._category_service = category_service or CategoryService()

    def get_home_catalog(self):
        categories = self._category_service.list_visible_categories({"level": MAIN_CATEGORY_LEVEL})
        shelves = (
            CategoryShelf(category, self._newest({"category": category.id}, CATEGORY_SHELF_LIMIT))
            for category in categories[:FEATURED_CATEGORY_LIMIT]
        )
        return HomeCatalog(
            categories=categories,
            new_arrivals=self._newest({}, NEW_ARRIVALS_LIMIT),
            category_shelves=[shelf for shelf in shelves if shelf.products],
        )

    def _newest(self, filters, limit):
        return list(self._catalog_service.list_product_cards({**filters, "ordering": NEWEST})[:limit])
