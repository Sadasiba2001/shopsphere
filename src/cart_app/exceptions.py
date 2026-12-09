from src.common.exceptions import ConflictError, InvalidInputError, NotFoundError


class CartItemNotFound(NotFoundError):
    default_message = "Cart item not found."


class ProductUnavailable(InvalidInputError):
    default_message = "This product is not available."
    field = "product_id"


class CartChangedConcurrently(ConflictError):
    default_message = "Your cart was changed by another request. Please try again."


class EmptyCart(InvalidInputError):
    default_message = "Your cart is empty."
    field = "cart"


class CheckoutItemsUnavailable(ConflictError):
    default_message = "Some items in your cart are unavailable or out of stock."

    def __init__(self, problems):
        super().__init__(errors={"items": problems})
