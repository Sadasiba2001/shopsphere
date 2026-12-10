from src.common.exceptions import ConflictError, InvalidInputError, NotFoundError


class ProductNotFound(NotFoundError):
    default_message = "Product not found."


class ProductArchived(ConflictError):
    default_message = "This product is archived. Restore it first."


class ProductNotArchived(ConflictError):
    default_message = "This product is not archived."


class CategoryNotFound(NotFoundError):
    default_message = "Category not found."


class ProductImageNotFound(NotFoundError):
    default_message = "Product image not found."


class InvalidCategory(InvalidInputError):
    default_message = "Select an active category."
    field = "category"


class InvalidDiscountPrice(InvalidInputError):
    default_message = "Discount price must be lower than the price."
    field = "discount_price"


class SkuInUse(ConflictError):
    default_message = "A product with this SKU already exists in your shop."
    field = "sku"


class CategoryNameInUse(ConflictError):
    default_message = "A category with this name already exists."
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
