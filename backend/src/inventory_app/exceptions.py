from src.common.exceptions import ConflictError, InvalidInputError, NotFoundError


class InventoryNotFound(NotFoundError):
    default_message = "Inventory not found."


class InsufficientStock(ConflictError):
    default_message = "Not enough stock available."
    field = "quantity"


class StockUnchanged(InvalidInputError):
    default_message = "The new quantity is the same as the current stock."
    field = "new_quantity"


class StockChangedConcurrently(ConflictError):
    default_message = "Stock was changed by another request. Please try again."


class InvalidOrderItems(InvalidInputError):
    default_message = "Order items must contain at least one product option with a positive quantity."
    field = "items"


class InvalidOrderReference(InvalidInputError):
    default_message = "An order reference is required."
    field = "reference"


class OrderDeductionNotFound(ConflictError):
    default_message = "No stock was deducted for this order reference."
    field = "reference"
