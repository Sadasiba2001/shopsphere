from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from src.orders_app.models import COUPON_CODE_LENGTH, MONEY_OPTIONS, Order
from src.products_app.models import Category, Product
from src.shops_app.models import Shop

MAX_PERCENTAGE = 100

coupon_code_validator = RegexValidator(
    r"^[A-Z0-9][A-Z0-9_-]{2,31}\Z",
    "Use 3 to 32 letters, digits, hyphens or underscores.",
)


class DiscountType(models.TextChoices):
    FIXED = "FIXED", "Fixed amount"
    PERCENTAGE = "PERCENTAGE", "Percentage"


class Coupon(models.Model):

    DiscountType = DiscountType

    code = models.CharField(max_length=COUPON_CODE_LENGTH, unique=True, validators=[coupon_code_validator])
    description = models.CharField(max_length=255, blank=True)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    discount_value = models.DecimalField(**MONEY_OPTIONS)
    maximum_discount = models.DecimalField(null=True, blank=True, **MONEY_OPTIONS)
    minimum_order_amount = models.DecimalField(default=0, **MONEY_OPTIONS)
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField(null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    usage_limit_per_customer = models.PositiveIntegerField(null=True, blank=True, default=1)
    is_active = models.BooleanField(default=True)
    products = models.ManyToManyField(Product, blank=True, related_name="coupons")
    categories = models.ManyToManyField(Category, blank=True, related_name="coupons")
    shops = models.ManyToManyField(Shop, blank=True, related_name="coupons")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_coupons",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(discount_type__in=DiscountType.values), name="coupon_type_valid"),
            models.CheckConstraint(
                condition=Q(discount_value__gt=0)
                & (Q(discount_type=DiscountType.FIXED) | Q(discount_value__lte=MAX_PERCENTAGE)),
                name="coupon_discount_valid",
            ),
            models.CheckConstraint(
                condition=Q(maximum_discount__isnull=True)
                | (Q(maximum_discount__gt=0) & Q(discount_type=DiscountType.PERCENTAGE)),
                name="coupon_maximum_discount_valid",
            ),
            models.CheckConstraint(condition=Q(minimum_order_amount__gte=0), name="coupon_minimum_non_negative"),
            models.CheckConstraint(
                condition=Q(ends_at__isnull=True) | Q(ends_at__gt=F("starts_at")),
                name="coupon_validity_period_valid",
            ),
            models.CheckConstraint(
                condition=(Q(usage_limit__isnull=True) | Q(usage_limit__gt=0))
                & (Q(usage_limit_per_customer__isnull=True) | Q(usage_limit_per_customer__gt=0)),
                name="coupon_usage_limits_positive",
            ),
        ]

    def __str__(self):
        return self.code


class CouponRedemption(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.PROTECT, related_name="redemptions")
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="coupon_redemption")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="coupon_redemptions")
    discount_amount = models.DecimalField(**MONEY_OPTIONS)
    released_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(discount_amount__gt=0), name="coupon_redemption_positive"),
        ]
        indexes = [
            models.Index(fields=["coupon", "customer"], name="coupon_redemption_customer_idx"),
        ]

    def __str__(self):
        return f"Coupon {self.coupon_id} on order {self.order_id}"
