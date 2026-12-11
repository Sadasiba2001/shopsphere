from django.db.models import Count, Q
from django.utils import timezone

from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.coupons_app.models import Coupon, CouponRedemption
from src.products_app.repositories.category_repository import CategoryRepository

SCOPE_FIELDS = ("products", "categories", "shops")

ORDERINGS = {
    **DATE_ORDERINGS,
    "code": ("code", "id"),
    "-code": ("-code", "-id"),
}


class CouponRepository:

    @staticmethod
    def create(fields, scope):
        coupon = Coupon.objects.create(**fields)
        for field_name, records in scope.items():
            getattr(coupon, field_name).set(records)
        return coupon

    @staticmethod
    def update(coupon, changes, scope):
        for field_name, value in changes.items():
            setattr(coupon, field_name, value)
        coupon.save(update_fields=[*changes, "updated_at"])
        for field_name, records in scope.items():
            getattr(coupon, field_name).set(records)

    @staticmethod
    def code_in_use(code):
        return Coupon.objects.filter(code=code).exists()

    @staticmethod
    def get_by_code(code, lock=False):
        coupons = Coupon.objects.select_for_update() if lock else Coupon.objects
        return coupons.filter(code=code).first()

    @staticmethod
    def lock(coupon_id):
        return Coupon.objects.select_for_update().filter(pk=coupon_id).first()

    @classmethod
    def get_by_id(cls, coupon_id):
        return cls._with_usage().filter(pk=coupon_id).first()

    @classmethod
    def list_all(cls, filters):
        coupons = cls._with_usage()
        if filters.get("search"):
            coupons = coupons.filter(Q(code__icontains=filters["search"]) | Q(description__icontains=filters["search"]))
        if filters.get("is_active") is not None:
            coupons = coupons.filter(is_active=filters["is_active"])
        return apply_ordering(coupons, ORDERINGS, filters.get("ordering"))

    @staticmethod
    def scope_ids(coupon):
        scope = {
            field_name: set(getattr(coupon, field_name).values_list("id", flat=True)) for field_name in SCOPE_FIELDS
        }
        if scope["categories"]:
            scope["categories"] = set(
                CategoryRepository.with_descendants(scope["categories"]).values_list("id", flat=True)
            )
        return scope

    @staticmethod
    def times_used(coupon_id, customer_id=None):
        redemptions = CouponRedemption.objects.filter(coupon_id=coupon_id, released_at__isnull=True)
        if customer_id is not None:
            redemptions = redemptions.filter(customer_id=customer_id)
        return redemptions.count()

    @staticmethod
    def redeem(coupon, order, discount):
        return CouponRedemption.objects.create(
            coupon=coupon,
            order=order,
            customer_id=order.customer_id,
            discount_amount=discount,
        )

    @staticmethod
    def release_for_order(order_id):
        CouponRedemption.objects.filter(order_id=order_id, released_at__isnull=True).update(released_at=timezone.now())

    @staticmethod
    def _with_usage():
        return Coupon.objects.prefetch_related(*SCOPE_FIELDS).annotate(
            times_used=Count("redemptions", filter=Q(redemptions__released_at__isnull=True), distinct=True)
        ).order_by("-created_at", "-id")
