from collections import defaultdict

from src.products_app.exceptions import CategoryHasProducts, InvalidParentCategory
from src.products_app.models import MAX_CATEGORY_LEVEL
from src.products_app.repositories.category_repository import CategoryRepository
from src.products_app.repositories.product_repository import ProductRepository

LISTED_PRODUCTS = 10
LISTED_SUBCATEGORIES = 10


def _subcategories_reason(names):
    counted = "1 subcategory that isn't" if len(names) == 1 else f"{len(names)} subcategories that aren't"
    remaining = len(names) - LISTED_SUBCATEGORIES
    suffix = f" and {remaining} more" if remaining > 0 else ""
    listed = ", ".join(names[:LISTED_SUBCATEGORIES])
    return f"It has {counted} being deleted: {listed}{suffix}. Delete or move {'it' if len(names) == 1 else 'them'} first."


class CategoryHierarchyService:

    def __init__(self, category_repository=CategoryRepository, product_repository=ProductRepository):
        self._category_repository = category_repository
        self._product_repository = product_repository

    def resolve_parent(self, parent_id, category=None):
        if parent_id is None:
            return None
        parent = self._category_repository.lock(parent_id)
        if parent is None:
            raise InvalidParentCategory()
        descendants = self._category_repository.descendants(category.id) if category else []
        if category and parent.id in {category.id, *(descendant.id for descendant in descendants)}:
            raise InvalidParentCategory("A category can't be placed under itself or one of its own subcategories.")
        if parent.level + self._height(category, descendants) > MAX_CATEGORY_LEVEL:
            raise InvalidParentCategory(f"Categories can be at most {MAX_CATEGORY_LEVEL} levels deep.")
        self._ensure_has_no_products(parent)
        return parent

    def deletion_blockers(self, category_ids):
        blockers = defaultdict(list)
        for category_id, names in self._category_repository.child_names_outside(category_ids).items():
            blockers[category_id].append(_subcategories_reason(names))
        for category_id, codes in self._category_repository.coupon_codes(category_ids).items():
            blockers[category_id].append(
                f"It is used by these coupons: {', '.join(codes)}. Remove it from them first."
            )
        return blockers

    def _ensure_has_no_products(self, parent):
        product_count = self._product_repository.count_in_categories([parent.id])
        if product_count:
            labels = self._product_repository.labels_in_category(parent.id, LISTED_PRODUCTS)
            raise CategoryHasProducts(parent.name, product_count, labels)

    @staticmethod
    def _height(category, descendants):
        if not descendants:
            return 1
        return 2 if all(descendant.parent_id == category.id for descendant in descendants) else 3
