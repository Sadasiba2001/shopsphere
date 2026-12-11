from django.db import IntegrityError, transaction

from src.coupons_app.exceptions import (
    CouponChangedConcurrently,
    CouponCodeInUse,
    CouponNotFound,
    InvalidCouponSettings,
)
from src.coupons_app.models import MAX_PERCENTAGE, DiscountType
from src.coupons_app.repositories.coupon_repository import SCOPE_FIELDS, CouponRepository

CHECKED_FIELDS = ("discount_type", "discount_value", "maximum_discount", "starts_at", "ends_at")


class CouponAdminService:

    def __init__(self, coupon_repository=CouponRepository):
        self._coupon_repository = coupon_repository

    def list_coupons(self, filters):
        return self._coupon_repository.list_all(filters)

    def get_coupon(self, coupon_id):
        coupon = self._coupon_repository.get_by_id(coupon_id)
        if coupon is None:
            raise CouponNotFound()
        return coupon

    def create_coupon(self, admin, data):
        fields, scope = self._split(data)
        self._validate(fields)
        if self._coupon_repository.code_in_use(fields["code"]):
            raise CouponCodeInUse()
        try:
            with transaction.atomic():
                coupon = self._coupon_repository.create({**fields, "created_by": admin}, scope)
        except IntegrityError as error:
            raise CouponCodeInUse() from error
        return self.get_coupon(coupon.id)

    def update_coupon(self, coupon_id, changes):
        fields, scope = self._split(changes)
        try:
            with transaction.atomic():
                coupon = self._coupon_repository.lock(coupon_id)
                if coupon is None:
                    raise CouponNotFound()
                self._validate({**{name: getattr(coupon, name) for name in CHECKED_FIELDS}, **fields})
                self._coupon_repository.update(coupon, fields, scope)
        except IntegrityError as error:
            raise CouponChangedConcurrently() from error
        return self.get_coupon(coupon_id)

    def set_active(self, coupon_id, is_active):
        return self.update_coupon(coupon_id, {"is_active": is_active})

    @staticmethod
    def _split(data):
        scope = {name: value for name, value in data.items() if name in SCOPE_FIELDS}
        fields = {name: value for name, value in data.items() if name not in SCOPE_FIELDS}
        return fields, scope

    @staticmethod
    def _validate(fields):
        is_percentage = fields["discount_type"] == DiscountType.PERCENTAGE
        if is_percentage and fields["discount_value"] > MAX_PERCENTAGE:
            raise InvalidCouponSettings("discount_value", "A percentage discount can't be more than 100.")
        if not is_percentage and fields.get("maximum_discount") is not None:
            raise InvalidCouponSettings("maximum_discount", "A maximum discount only applies to percentage coupons.")
        starts_at, ends_at = fields.get("starts_at"), fields.get("ends_at")
        if starts_at and ends_at and ends_at <= starts_at:
            raise InvalidCouponSettings("ends_at", "The end must be after the start.")
