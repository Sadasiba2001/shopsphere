from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.coupons_app.models import COUPON_CODE_LENGTH, Coupon, DiscountType, coupon_code_validator
from src.coupons_app.repositories.coupon_repository import ORDERINGS
from src.coupons_app.services.coupon_policy import coupon_state
from src.products_app.models import Category, Product
from src.shops_app.models import Shop

MONEY_FIELD_OPTIONS = {"max_digits": 12, "decimal_places": 2}
MIN_AMOUNT = Decimal("0.01")


class CouponCodeField(serializers.CharField):

    def __init__(self, **options):
        super().__init__(max_length=COUPON_CODE_LENGTH, **options)

    def to_internal_value(self, data):
        return super().to_internal_value(data).upper()


class ScopeField(serializers.PrimaryKeyRelatedField):

    @classmethod
    def many_init(cls, *args, **options):
        options.setdefault("required", False)
        options["allow_empty"] = True
        return super().many_init(*args, **options)


class CouponUpdateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    description = serializers.CharField(max_length=255, required=False, allow_blank=True)
    discount_type = serializers.ChoiceField(choices=DiscountType.choices, required=False)
    discount_value = serializers.DecimalField(min_value=MIN_AMOUNT, required=False, **MONEY_FIELD_OPTIONS)
    maximum_discount = serializers.DecimalField(
        min_value=MIN_AMOUNT,
        required=False,
        allow_null=True,
        **MONEY_FIELD_OPTIONS,
    )
    minimum_order_amount = serializers.DecimalField(min_value=Decimal("0"), required=False, **MONEY_FIELD_OPTIONS)
    starts_at = serializers.DateTimeField(required=False)
    ends_at = serializers.DateTimeField(required=False, allow_null=True)
    usage_limit = serializers.IntegerField(min_value=1, max_value=1_000_000_000, required=False, allow_null=True)
    usage_limit_per_customer = serializers.IntegerField(
        min_value=1,
        max_value=1_000_000,
        required=False,
        allow_null=True,
    )
    products = ScopeField(many=True, queryset=Product.objects.all())
    categories = ScopeField(many=True, queryset=Category.objects.all())
    shops = ScopeField(many=True, queryset=Shop.objects.all())

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide at least one coupon field to update.")
        return attrs


class CouponCreateSerializer(CouponUpdateSerializer):
    code = CouponCodeField(validators=[coupon_code_validator])
    discount_type = serializers.ChoiceField(choices=DiscountType.choices)
    discount_value = serializers.DecimalField(min_value=MIN_AMOUNT, **MONEY_FIELD_OPTIONS)
    starts_at = serializers.DateTimeField(required=False, default=timezone.now)
    is_active = serializers.BooleanField(required=False, default=True)


class CouponListQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, max_length=100)
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)
    ordering = ordering_field(ORDERINGS)


class CouponSerializer(serializers.ModelSerializer):
    times_used = serializers.IntegerField(read_only=True)
    state = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()
    shops = serializers.SerializerMethodField()

    class Meta:
        model = Coupon
        fields = (
            "id",
            "code",
            "description",
            "discount_type",
            "discount_value",
            "maximum_discount",
            "minimum_order_amount",
            "starts_at",
            "ends_at",
            "usage_limit",
            "usage_limit_per_customer",
            "times_used",
            "is_active",
            "state",
            "products",
            "categories",
            "shops",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_state(self, coupon):
        return coupon_state(coupon, coupon.times_used, timezone.now())

    def get_products(self, coupon):
        return self._named(coupon.products)

    def get_categories(self, coupon):
        return self._named(coupon.categories)

    def get_shops(self, coupon):
        return self._named(coupon.shops)

    @staticmethod
    def _named(records):
        return [{"id": record.id, "name": record.name} for record in records.all()]
