from src.common.exceptions import ConflictError, NotFoundError


class AddressNotFound(NotFoundError):
    default_message = "Address not found."


class AddressChangedConcurrently(ConflictError):
    default_message = "Your addresses were changed by another request. Please try again."
