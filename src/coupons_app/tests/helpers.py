from decimal import Decimal

from src.coupons_app.models import Coupon, DiscountType


def create_coupon(code="SAVE10", products=(), categories=(), shops=(), **fields):
    defaults = {"discount_type": DiscountType.PERCENTAGE, "discount_value": Decimal("10")}
    coupon = Coupon.objects.create(code=code, **{**defaults, **fields})
    coupon.products.set(products)
    coupon.categories.set(categories)
    coupon.shops.set(shops)
    return coupon
