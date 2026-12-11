from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce, TruncDate, TruncWeek

from src.inventory_app.models import Inventory
from src.orders_app.models import Order, OrderItem, OrderPaymentStatus, OrderStatus
from src.payments_app.models import Refund, RefundStatus
from src.products_app.models import Product
from src.shops_app.models import Shop
from src.shops_app.services.shop_status_policy import SELLABLE_STATUSES

MONEY = DecimalField(max_digits=14, decimal_places=2)
ZERO_MONEY = Value(0, output_field=MONEY)
COLLECTED_STATUSES = (OrderPaymentStatus.PAID, OrderPaymentStatus.PARTIALLY_REFUNDED, OrderPaymentStatus.REFUNDED)
NET_ITEM_VALUE = ExpressionWrapper(F("item_total") - F("coupon_discount"), output_field=MONEY)


def _money_sum(expression, **options):
    return Coalesce(Sum(expression, **options), ZERO_MONEY)


def _orders(start, end):
    return Order.objects.filter(created_at__gte=start, created_at__lt=end)


def _sold_items(start, end):
    return OrderItem.objects.filter(created_at__gte=start, created_at__lt=end).exclude(status=OrderStatus.CANCELLED)


def _sales():
    return {"units_sold": Coalesce(Sum("quantity"), 0), "net_sales": _money_sum(NET_ITEM_VALUE)}


class BusinessMetricsRepository:

    @staticmethod
    def order_totals(start, end):
        active = ~Q(status=OrderStatus.CANCELLED)
        return _orders(start, end).aggregate(
            orders=Count("id"),
            cancelled_orders=Count("id", filter=Q(status=OrderStatus.CANCELLED)),
            paid_orders=Count(
                "id",
                filter=Q(payment_status__in=(OrderPaymentStatus.PAID, OrderPaymentStatus.PARTIALLY_REFUNDED)),
            ),
            refunded_orders=Count("id", filter=Q(payment_status=OrderPaymentStatus.REFUNDED)),
            order_value=_money_sum("total_amount", filter=active),
            delivery_charges=_money_sum("delivery_charge", filter=active),
        )

    @staticmethod
    def order_status_counts(start, end):
        rows = _orders(start, end).order_by().values("status").annotate(count=Count("id"))
        return {row["status"]: row["count"] for row in rows}

    @staticmethod
    def item_totals(start, end):
        return _sold_items(start, end).aggregate(
            units_sold=Coalesce(Sum("quantity"), 0),
            gross_sales=_money_sum("item_total"),
            coupon_discounts=_money_sum("coupon_discount"),
            net_sales=_money_sum(NET_ITEM_VALUE),
            collected_sales=_money_sum(NET_ITEM_VALUE, filter=Q(order__payment_status__in=COLLECTED_STATUSES)),
        )

    @staticmethod
    def processed_refunds(start, end):
        return Refund.objects.filter(
            status=RefundStatus.PROCESSED,
            created_at__gte=start,
            created_at__lt=end,
        ).aggregate(refunds=Count("id"), refunded_amount=_money_sum("amount"))

    @staticmethod
    def sales_trend(start, end, weekly, tzinfo):
        bucket = TruncWeek("created_at", tzinfo=tzinfo) if weekly else TruncDate("created_at", tzinfo=tzinfo)
        return list(
            _sold_items(start, end)
            .annotate(period=bucket)
            .order_by()
            .values("period")
            .annotate(orders=Count("order_id", distinct=True), **_sales())
            .order_by("period")
        )

    @staticmethod
    def top_products(start, end, limit):
        return list(
            _sold_items(start, end)
            .order_by()
            .values("product_id", "product_name", "shop_name")
            .annotate(**_sales())
            .order_by("-units_sold", "-net_sales")[:limit]
        )

    @staticmethod
    def top_categories(start, end, limit):
        return list(
            _sold_items(start, end)
            .order_by()
            .annotate(category=Coalesce(F("product__category__name"), Value("Uncategorised")))
            .values("category")
            .annotate(**_sales())
            .order_by("-net_sales")[:limit]
        )

    @staticmethod
    def top_shops(start, end, limit):
        return list(
            _sold_items(start, end)
            .order_by()
            .values("shop_id", "shop_name")
            .annotate(orders=Count("order_id", distinct=True), **_sales())
            .order_by("-net_sales")[:limit]
        )

    @staticmethod
    def catalogue_counts():
        return {
            "active_products": Product.objects.filter(is_active=True).count(),
            "selling_shops": Shop.objects.filter(approval_status__in=SELLABLE_STATUSES).count(),
        }

    @staticmethod
    def stock_counts():
        return Inventory.objects.filter(
            variant__is_active=True,
            product__is_active=True,
        ).aggregate(
            out_of_stock=Count("id", filter=Q(available_quantity=0)),
            low_stock=Count("id", filter=Q(available_quantity__gt=0, available_quantity__lte=F("low_stock_threshold"))),
        )

    @staticmethod
    def lowest_stock(limit):
        return list(
            Inventory.objects.filter(
                variant__is_active=True,
                product__is_active=True,
                available_quantity__lte=F("low_stock_threshold"),
            )
            .order_by("available_quantity", "id")
            .values(
                "product_id",
                "product__name",
                "product__shop__name",
                "variant__size",
                "variant__color",
                "available_quantity",
                "low_stock_threshold",
            )[:limit]
        )
