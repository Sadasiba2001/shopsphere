from dataclasses import dataclass

from django.db import IntegrityError, transaction

from src.common.slugs import generate_unique_slug
from src.products_app.exceptions import (
    CategoriesNotDeletable,
    CategoryNameInUse,
    CategoryNamesInUse,
    CategoryNotDeletable,
    CategoryNotFound,
    CategoryNotSelectable,
    InvalidCategory,
    InvalidMoveTarget,
    InvalidProductSelection,
    UnknownCategories,
)
from src.products_app.repositories.category_repository import CategoryRepository
from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.category_hierarchy_service import CategoryHierarchyService

SLUG_BASE_MAX_LENGTH = 100
DEFAULT_SLUG_BASE = "category"
RESERVED_SLUGS = frozenset({"admin"})


@dataclass(frozen=True)
class CategoryDeletion:
    deleted_category_ids: list
    unassigned_product_count: int


def in_tree_order(categories):
    return sorted(
        categories,
        key=lambda category: [(ancestor.name.lower(), ancestor.id) for ancestor in category.lineage],
    )


class CategoryService:

    def __init__(
        self,
        category_repository=CategoryRepository,
        product_repository=ProductRepository,
        hierarchy_service=None,
    ):
        self._category_repository = category_repository
        self._product_repository = product_repository
        self._hierarchy_service = hierarchy_service or CategoryHierarchyService(
            category_repository, product_repository
        )

    def list_visible_categories(self, filters=None):
        return in_tree_order(self._category_repository.list_visible(filters))

    def get_visible_category_by_slug(self, slug):
        category = self._category_repository.get_visible_by_slug(slug)
        if category is None:
            raise CategoryNotFound()
        return category

    def lock_selectable_category(self, category_id):
        category = self._category_repository.lock(category_id)
        if category is None or not category.is_visible:
            raise InvalidCategory()
        if self._category_repository.child_count(category.id):
            raise CategoryNotSelectable(category.name)
        return category

    def list_categories(self, filters=None):
        return self._category_repository.list_all(filters)

    def list_category_tree(self):
        return in_tree_order(self._category_repository.list_all())

    def get_category(self, category_id):
        category = self._category_repository.get_with_counts(category_id)
        if category is None:
            raise CategoryNotFound()
        return category

    def deletion_blockers(self, category):
        return self._hierarchy_service.deletion_blockers([category.id])[category.id]

    def create_category(self, data):
        fields = dict(data)
        parent_id = fields.pop("parent", None)
        self._ensure_name_available(fields["name"], parent_id)
        slug = generate_unique_slug(
            fields["name"],
            self._category_repository.slug_exists,
            SLUG_BASE_MAX_LENGTH,
            DEFAULT_SLUG_BASE,
            RESERVED_SLUGS,
        )
        try:
            with transaction.atomic():
                if parent_id is not None:
                    self._category_repository.lock_hierarchy()
                parent = self._hierarchy_service.resolve_parent(parent_id)
                category = self._category_repository.create(slug=slug, parent=parent, **fields)
        except IntegrityError:
            self._ensure_name_available(fields["name"], parent_id)
            raise
        return self.get_category(category.id)

    def create_categories(self, items):
        """Create several categories at once. All-or-nothing: if any one fails, none are saved."""
        self._ensure_names_available(items)
        with transaction.atomic():
            return [self.create_category(item) for item in items]

    def update_category(self, category_id, changes):
        fields = dict(changes)
        category = self.get_category(category_id)
        name = fields.get("name", category.name)
        parent_id = fields.get("parent", category.parent_id)
        try:
            with transaction.atomic():
                if "parent" in fields:
                    self._category_repository.lock_hierarchy()
                    category = self.get_category(category_id)
                    fields["parent"] = self._hierarchy_service.resolve_parent(parent_id, category)
                self._ensure_name_available(name, parent_id, category.id)
                self._category_repository.update_fields(category, fields)
        except IntegrityError:
            self._ensure_name_available(name, parent_id, category.id)
            raise
        return self.get_category(category_id)

    def delete_category(self, category_id):
        with transaction.atomic():
            self._category_repository.lock_hierarchy()
            category = self._category_repository.get_by_id(category_id)
            if category is None:
                raise CategoryNotFound()
            reasons = self.deletion_blockers(category)
            if reasons:
                raise CategoryNotDeletable(category.name, reasons)
            return self._delete([category])

    def delete_categories(self, category_ids):
        with transaction.atomic():
            self._category_repository.lock_hierarchy()
            categories = in_tree_order(self._category_repository.list_by_ids(category_ids))
            unknown_ids = sorted(set(category_ids) - {category.id for category in categories})
            if unknown_ids:
                raise UnknownCategories(unknown_ids)
            blockers = self._hierarchy_service.deletion_blockers(category_ids)
            if blockers:
                raise CategoriesNotDeletable(
                    [(category, blockers[category.id]) for category in categories if category.id in blockers]
                )
            return self._delete(categories)

    def move_products(self, category_id, target_id, product_ids=None):
        source = self.get_category(category_id)
        if source.id == target_id:
            raise InvalidMoveTarget()
        with transaction.atomic():
            target = self.lock_selectable_category(target_id)
            moved = self._product_repository.move_to_category(source.id, target.id, product_ids)
            if product_ids is not None and moved != len(set(product_ids)):
                raise InvalidProductSelection()
        return moved

    def _delete(self, categories):
        category_ids = [category.id for category in categories]
        product_count = self._product_repository.count_in_categories(category_ids)
        self._category_repository.delete_all(categories)
        return CategoryDeletion(category_ids, product_count)

    def _ensure_name_available(self, name, parent_id, exclude_category_id=None):
        if self._category_repository.name_in_use(name, parent_id, exclude_category_id):
            raise CategoryNameInUse()

    def _ensure_names_available(self, items):
        requested = {(item.get("parent"), item["name"].lower()) for item in items}
        existing = self._category_repository.names_in_use([item["name"] for item in items])
        taken = [name for parent_id, name in existing if (parent_id, name.lower()) in requested]
        if taken:
            raise CategoryNamesInUse(sorted(taken, key=str.lower))
