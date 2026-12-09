from src.common.exceptions import ConflictError, ForbiddenError, NotFoundError


class OrderNotFound(NotFoundError):
    default_message = "Order not found."


class InvalidOrderTransition(ConflictError):

    def __init__(self, done_label):
        super().__init__(f"No items in this order can be {done_label}.")


class ShopCannotFulfilOrders(ForbiddenError):
    default_message = "Your shop must be approved before you can update orders."


class OrderNumberUnavailable(ConflictError):
    default_message = "Could not generate an order number. Please try again."
