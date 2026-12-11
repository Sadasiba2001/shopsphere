from django.utils import timezone

from src.cart_app.services.cart_pricing import ZERO
from src.coupons_app.exceptions import CouponNotApplicable
from src.coupons_app.repositories.coupon_repository import CouponRepository
from src.coupons_app.services.coupon_policy import (
    AppliedCoupon,
    CouponState,
    coupon_state,
    discount_for,
    split_discount,
)
from src.payments_app.services.payment_policy import MINIMUM_PAYABLE_AMOUNT

STATE_MESSAGES = {
    CouponState.SCHEDULED: "This coupon can't be used yet.",
    CouponState.EXPIRED: "This coupon has expired.",
    CouponState.USED_UP: "This coupon has reached its usage limit.",
}


class CouponService:

    def __init__(self, coupon_repository=CouponRepository):
        self._coupon_repository = coupon_repository

    def apply(self, customer, code, summary, for_order=False):
        coupon = self._coupon_repository.get_by_code(code, lock=for_order)
        self._ensure_usable(coupon, customer)
        items_total = summary.subtotal - summary.discount_total
        if items_total < coupon.minimum_order_amount:
            raise CouponNotApplicable(
                f"Your items must total at least ₹{coupon.minimum_order_amount} to use this coupon."
            )
        lines = self._eligible_lines(coupon, summary.lines)
        if not lines:
            raise CouponNotApplicable("This coupon doesn't apply to the items in your cart.")
        eligible_total = sum((line.item_total for line in lines), ZERO)
        discount = discount_for(coupon, eligible_total, summary.total - MINIMUM_PAYABLE_AMOUNT)
        if discount <= 0:
            raise CouponNotApplicable("This order is too small to use a coupon.")
        return AppliedCoupon(coupon=coupon, discount=discount, line_discounts=split_discount(discount, lines))

    def redeem(self, applied_coupon, order):
        self._coupon_repository.redeem(applied_coupon.coupon, order, applied_coupon.discount)

    def release(self, order_id):
        self._coupon_repository.release_for_order(order_id)

    def _ensure_usable(self, coupon, customer):
        if coupon is None:
            raise CouponNotApplicable()
        state = coupon_state(coupon, self._coupon_repository.times_used(coupon.id), timezone.now())
        if state != CouponState.ACTIVE:
            raise CouponNotApplicable(STATE_MESSAGES.get(state))
        customer_limit = coupon.usage_limit_per_customer
        if customer_limit is not None and self._coupon_repository.times_used(coupon.id, customer.id) >= customer_limit:
            raise CouponNotApplicable("You have already used this coupon.")

    def _eligible_lines(self, coupon, lines):
        scope = self._coupon_repository.scope_ids(coupon)
        if not any(scope.values()):
            return lines
        return [
            line
            for line in lines
            if line.product.id in scope["products"]
            or line.product.category_id in scope["categories"]
            or line.product.shop_id in scope["shops"]
        ]
