from src.common.exceptions import ConflictError, InvalidInputError, NotFoundError


class CouponNotFound(NotFoundError):
    default_message = "Coupon not found."


class CouponCodeInUse(ConflictError):
    default_message = "A coupon with this code already exists."
    field = "code"


class CouponChangedConcurrently(ConflictError):
    default_message = "This coupon was changed by another request. Please try again."


class InvalidCouponSettings(InvalidInputError):

    def __init__(self, field, message):
        super().__init__(message, {field: [message]})


class CouponNotApplicable(InvalidInputError):
    default_message = "This coupon code is not valid."
    field = "coupon_code"
