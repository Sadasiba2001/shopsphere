from src.common.exceptions import (
    ConflictError,
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
)

REQUIRED_FOR_SUBMISSION_MESSAGE = "This field is required before the shop can be submitted."


class ShopNotFound(NotFoundError):
    default_message = "Shop not found."


class ShopAlreadyExists(ConflictError):
    default_message = "You already have a shop."


class GstNumberInUse(ConflictError):
    default_message = "This GST number is already registered to another shop."
    field = "gst_number"


class OnlySellersCanOwnShops(ForbiddenError):
    default_message = "Only sellers can own a shop."


class ShopNotApproved(ForbiddenError):
    default_message = "The shop must be approved before it can sell."


class InvalidShopTransition(ConflictError):
    field = "approval_status"

    def __init__(self, action, current_status):
        super().__init__(f"Cannot {action} a shop whose status is {current_status}.")


class ShopLocked(ConflictError):

    def __init__(self, current_status):
        super().__init__(f"Shop details cannot be changed while the shop is {current_status}.")


class ShopFieldsLocked(ConflictError):
    default_message = "Some fields cannot be changed after approval."

    def __init__(self, field_names):
        super().__init__(
            errors={field_name: ["This field cannot be changed after approval."] for field_name in field_names}
        )


class ShopIncomplete(InvalidInputError):
    default_message = "The shop is missing information required for submission."

    def __init__(self, missing_fields):
        super().__init__(
            errors={field_name: [REQUIRED_FOR_SUBMISSION_MESSAGE] for field_name in missing_fields}
        )
