from src.products_app.models import Category


class CategoryRepository:

    @staticmethod
    def create(slug, **fields):
        return Category.objects.create(slug=slug, **fields)

    @staticmethod
    def slug_exists(slug):
        return Category.objects.filter(slug=slug).exists()

    @staticmethod
    def name_in_use(name, exclude_category_id=None):
        return Category.objects.filter(name__iexact=name).exclude(pk=exclude_category_id).exists()

    @staticmethod
    def get_by_id(category_id):
        return Category.objects.filter(pk=category_id).first()

    @staticmethod
    def get_active_by_id(category_id):
        return Category.objects.filter(pk=category_id, is_active=True).first()

    @staticmethod
    def get_active_by_slug(slug):
        return Category.objects.filter(slug=slug, is_active=True).first()

    @staticmethod
    def list(is_active=None):
        categories = Category.objects.all()
        if is_active is not None:
            categories = categories.filter(is_active=is_active)
        return categories

    @staticmethod
    def update_fields(category, changes):
        for field_name, value in changes.items():
            setattr(category, field_name, value)
        category.save(update_fields=[*changes, "updated_at"])
        return category
