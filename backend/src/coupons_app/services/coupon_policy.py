from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from src.cart_app.services.cart_pricing import MONEY_STEP, ZERO, money
from src.coupons_app.models import DiscountType


class CouponState:
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SCHEDULED = "SCHEDULED"
    EXPIRED = "EXPIRED"
    USED_UP = "USED_UP"


@dataclass(frozen=True)
class AppliedCoupon:
    coupon: object
    discount: Decimal
    line_discounts: dict

    @property
    def code(self):
        return self.coupon.code


def coupon_state(coupon, times_used, now):
    if not coupon.is_active:
        return CouponState.INACTIVE
    if now < coupon.starts_at:
        return CouponState.SCHEDULED
    if coupon.ends_at is not None and now >= coupon.ends_at:
        return CouponState.EXPIRED
    if coupon.usage_limit is not None and times_used >= coupon.usage_limit:
        return CouponState.USED_UP
    return CouponState.ACTIVE


def discount_for(coupon, eligible_total, largest_discount):
    if coupon.discount_type == DiscountType.PERCENTAGE:
        discount = money(eligible_total * coupon.discount_value / 100)
        if coupon.maximum_discount is not None:
            discount = min(discount, coupon.maximum_discount)
    else:
        discount = coupon.discount_value
    return min(discount, eligible_total, largest_discount)


def split_discount(discount, lines):
    lines_total = sum((line.item_total for line in lines), ZERO)
    shares = {
        line.id: (discount * line.item_total / lines_total).quantize(MONEY_STEP, rounding=ROUND_DOWN) for line in lines
    }
    remainder = discount - sum(shares.values(), ZERO)
    for line in lines:
        extra = min(remainder, line.item_total - shares[line.id])
        shares[line.id] += extra
        remainder -= extra
    return shares
