from django.db import IntegrityError, transaction

from src.common.slugs import generate_unique_slug
from src.products_app.exceptions import CategoryNameInUse, CategoryNamesInUse, CategoryNotFound, InvalidCategory
from src.products_app.repositories.category_repository import CategoryRepository

SLUG_BASE_MAX_LENGTH = 100
DEFAULT_SLUG_BASE = "category"
RESERVED_SLUGS = frozenset({"admin"})


class CategoryService:

    def __init__(self, category_repository=CategoryRepository):
        self._category_repository = category_repository

    def list_active_categories(self):
        return self._category_repository.list(is_active=True)

    def get_active_category_by_slug(self, slug):
        category = self._category_repository.get_active_by_slug(slug)
        if category is None:
            raise CategoryNotFound()
        return category

    def get_selectable_category(self, category_id):
        category = self._category_repository.get_active_by_id(category_id)
        if category is None:
            raise InvalidCategory()
        return category

    def list_categories(self, is_active=None):
        return self._category_repository.with_product_counts(self._category_repository.list(is_active))

    def product_counts(self, category):
        """(total, available) product counts, read from the list annotation when present."""
        total = getattr(category, "product_count", None)
        available = getattr(category, "available_product_count", None)
        if total is None or available is None:
            return self._category_repository.product_counts(category)
        return total, available

    def get_category(self, category_id):
        category = self._category_repository.get_by_id(category_id)
        if category is None:
            raise CategoryNotFound()
        return category

    def create_category(self, data):
        self._ensure_name_available(data["name"])
        slug = generate_unique_slug(
            data["name"],
            self._category_repository.slug_exists,
            SLUG_BASE_MAX_LENGTH,
            DEFAULT_SLUG_BASE,
            RESERVED_SLUGS,
        )
        try:
            with transaction.atomic():
                return self._category_repository.create(slug=slug, **data)
        except IntegrityError:
            self._ensure_name_available(data["name"])
            raise

    def create_categories(self, items):
        """Create several categories at once. All-or-nothing: if any one fails, none are saved."""
        existing_names = self._category_repository.names_in_use([item["name"] for item in items])
        if existing_names:
            raise CategoryNamesInUse(sorted(existing_names, key=str.lower))
        with transaction.atomic():
            return [self.create_category(item) for item in items]

    def update_category(self, category_id, changes):
        category = self.get_category(category_id)
        if "name" in changes:
            self._ensure_name_available(changes["name"], category.id)
        try:
            with transaction.atomic():
                return self._category_repository.update_fields(category, changes)
        except IntegrityError:
            self._ensure_name_available(changes.get("name"), category.id)
            raise

    def _ensure_name_available(self, name, exclude_category_id=None):
        if name and self._category_repository.name_in_use(name, exclude_category_id):
            raise CategoryNameInUse()
