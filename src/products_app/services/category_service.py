from django.db import IntegrityError, transaction

from src.common.slugs import generate_unique_slug
from src.products_app.exceptions import CategoryNameInUse, CategoryNotFound, InvalidCategory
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
        return self._category_repository.list(is_active)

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
