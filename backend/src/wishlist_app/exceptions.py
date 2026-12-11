from src.common.exceptions import NotFoundError


class WishlistItemNotFound(NotFoundError):
    default_message = "This product is not in your wishlist."
