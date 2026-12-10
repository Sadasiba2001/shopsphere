from src.products_app.exceptions import CategoryHasProducts, InvalidParentCategory
from src.products_app.models import MAX_CATEGORY_LEVEL
from src.products_app.repositories.category_repository import CategoryRepository
from src.products_app.repositories.product_repository import ProductRepository

LISTED_PRODUCTS = 10


def _counted(count, singular, plural):
    return f"{count} {singular if count == 1 else plural}"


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

    def deletion_blockers(self, category):
        reasons = []
        child_count = self._category_repository.child_count(category.id)
        if child_count:
            reasons.append(
                f"It has {_counted(child_count, 'subcategory', 'subcategories')}. Delete or move them first."
            )
        product_count = self._product_repository.count_in_category(category.id)
        if product_count:
            reasons.append(
                f"It has {_counted(product_count, 'product', 'products')}, including archived ones. "
                "Move them to another category first."
            )
        coupon_codes = self._category_repository.coupon_codes(category)
        if coupon_codes:
            reasons.append(f"It is used by these coupons: {', '.join(coupon_codes)}. Remove it from them first.")
        return reasons

    def _ensure_has_no_products(self, parent):
        product_count = self._product_repository.count_in_category(parent.id)
        if product_count:
            labels = self._product_repository.labels_in_category(parent.id, LISTED_PRODUCTS)
            raise CategoryHasProducts(parent.name, product_count, labels)

    @staticmethod
    def _height(category, descendants):
        if not descendants:
            return 1
        return 2 if all(descendant.parent_id == category.id for descendant in descendants) else 3
