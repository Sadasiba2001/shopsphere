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


class OrderItemNotFound(NotFoundError):
    default_message = "One or more of these items are not part of this order."


class ItemsNotEligible(ConflictError):

    def __init__(self, done_label):
        super().__init__(f"One or more of these items can no longer be {done_label}.")


class OrderTotalChanged(ConflictError):
    default_message = "The order total has changed. Review the updated summary and place the order again."


class OrderPartyUnavailable(ConflictError):
    default_message = "An account involved in this order is no longer available. Review your cart and try again."
