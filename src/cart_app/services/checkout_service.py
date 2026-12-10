from dataclasses import dataclass

from src.cart_app.exceptions import CheckoutItemsUnavailable, EmptyCart
from src.cart_app.services.cart_pricing import ZERO
from src.cart_app.services.cart_service import CartService
from src.coupons_app.services.coupon_service import CouponService
from src.customers_app.services.address_service import AddressService


@dataclass(frozen=True)
class CheckoutPreview:
    address: object
    summary: object
    coupon: object = None

    @property
    def coupon_code(self):
        return self.coupon.code if self.coupon else ""

    @property
    def coupon_discount(self):
        return self.coupon.discount if self.coupon else ZERO

    @property
    def total(self):
        return self.summary.total - self.coupon_discount

    def coupon_discount_for(self, line):
        return self.coupon.line_discounts.get(line.id, ZERO) if self.coupon else ZERO


class CheckoutService:

    def __init__(self, cart_service=None, address_service=None, coupon_service=None):
        self._cart_service = cart_service or CartService()
        self._address_service = address_service or AddressService()
        self._coupon_service = coupon_service or CouponService()

    def preview(self, customer, address_id, coupon_code="", for_order=False):
        address = self._address_service.get_my_address(customer, address_id)
        summary = self._cart_service.get_my_cart(customer)
        if not summary.lines:
            raise EmptyCart()
        if summary.has_issues:
            raise CheckoutItemsUnavailable(summary.problems)
        coupon = self._coupon_service.apply(customer, coupon_code, summary, for_order) if coupon_code else None
        return CheckoutPreview(address=address, summary=summary, coupon=coupon)
