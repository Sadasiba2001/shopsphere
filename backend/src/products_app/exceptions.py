from src.common.exceptions import ConflictError, InvalidInputError, NotFoundError


class ProductNotFound(NotFoundError):
    default_message = "Product not found."


class ProductArchived(ConflictError):
    default_message = "This product is archived. Restore it first."


class ProductNotArchived(ConflictError):
    default_message = "This product is not archived."


class VariantNotFound(NotFoundError):
    default_message = "Size or colour not found."


class VariantRequired(InvalidInputError):
    default_message = "Choose a size or colour."
    field = "variant_id"


class VariantUnavailable(InvalidInputError):
    default_message = "This size or colour is not available."
    field = "variant_id"


class DuplicateVariant(ConflictError):
    default_message = "Each size and colour can be added only once."
    field = "options"


class InconsistentVariants(ConflictError):
    default_message = (
        "Every active option needs the same details: only sizes, only colours, or both. "
        "Turn off the options that don't match first."
    )
    field = "options"


class VariantLimitReached(ConflictError):
    default_message = "This product already has the maximum number of sizes and colours."
    field = "options"


class CategoryNotFound(NotFoundError):
    default_message = "Category not found."


class ProductImageNotFound(NotFoundError):
    default_message = "Product image not found."


class InvalidCategory(InvalidInputError):
    default_message = "Select an active category."
    field = "category"


class CategoryNotSelectable(InvalidCategory):

    def __init__(self, category_name):
        super().__init__(f"{category_name} has subcategories. Choose the most specific one.")


class InvalidParentCategory(InvalidInputError):
    default_message = "Select a valid parent category."
    field = "parent"


class InvalidMoveTarget(InvalidInputError):
    default_message = "The products are already in this category."
    field = "category"


class InvalidProductSelection(InvalidInputError):
    default_message = "Some of the selected products are not in this category."
    field = "products"


class CategoryHasProducts(ConflictError):
    field = "parent"

    def __init__(self, category_name, product_count, product_labels):
        listed = ", ".join(product_labels)
        remaining = product_count - len(product_labels)
        suffix = f" and {remaining} more" if remaining > 0 else ""
        message = (
            f"{category_name} can't have subcategories while it has products. "
            f"Move these products to another category first: {listed}{suffix}."
        )
        super().__init__(message, {self.field: [message], "products": product_labels})


class CategoryNotDeletable(ConflictError):
    field = "category"

    def __init__(self, category_name, reasons):
        message = f"{category_name} can't be deleted. {' '.join(reasons)}"
        super().__init__(message, {self.field: reasons})


class UnknownCategories(InvalidInputError):
    field = "categories"

    def __init__(self, category_ids):
        listed = ", ".join(str(category_id) for category_id in category_ids)
        super().__init__(f"No categories were deleted. These category IDs don't exist: {listed}.")


class CategoriesNotDeletable(ConflictError):
    field = "categories"

    def __init__(self, reasons_by_category):
        details = [f"{category.path_label}: {' '.join(reasons)}" for category, reasons in reasons_by_category]
        count = f"{len(details)} of them" if len(details) > 1 else "one of them"
        super().__init__(
            f"No categories were deleted because {count} can't be deleted.",
            {self.field: details, "blocking_category_ids": [category.id for category, _ in reasons_by_category]},
        )


class InvalidDiscountPrice(InvalidInputError):
    default_message = "Discount price must be lower than the price."
    field = "discount_price"


class SkuInUse(ConflictError):
    default_message = "A product with this SKU already exists in your shop."
    field = "sku"


class CategoryNameInUse(ConflictError):
    default_message = "A category with this name already exists at this level."
    field = "name"


class CategoryNamesInUse(ConflictError):
    default_message = "Some category names already exist."
    field = "categories"

    def __init__(self, names):
        message = f"These category names already exist: {', '.join(names)}."
        super().__init__(message, {self.field: [message]})


class ProductImageLimitReached(ConflictError):
    default_message = "This product already has the maximum number of images."
    field = "image"
