from src.common.exceptions import ConflictError, ForbiddenError, NotFoundError


class ReviewNotFound(NotFoundError):
    default_message = "Review not found."


class ProductNotPurchased(ForbiddenError):
    default_message = "You can review a product after it has been delivered to you."


class ReviewAlreadyExists(ConflictError):
    default_message = "You have already reviewed this product. Edit your review instead."


class ReviewStatusUnchanged(ConflictError):

    def __init__(self, is_active):
        super().__init__(f"This review is already {'active' if is_active else 'deactivated'}.")
