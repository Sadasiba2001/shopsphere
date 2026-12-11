from django.db.models import Case, IntegerField, OuterRef, Subquery, Sum, Value, When
from django.db.models.functions import Coalesce

from src.orders_app.models import OrderItem, OrderStatus


def _units_sold_since(since):
    sold = (
        OrderItem.objects.filter(product_id=OuterRef("pk"), created_at__gte=since)
        .exclude(status=OrderStatus.CANCELLED)
        .order_by()
        .values("product_id")
        .annotate(units=Sum("quantity"))
        .values("units")
    )
    return Coalesce(Subquery(sold), 0)


class ProductRankingRepository:

    @staticmethod
    def popular_ids(products, since, limit):
        ranked = products.prefetch_related(None).annotate(units_sold=_units_sold_since(since)).order_by(
            "-units_sold",
            "-review_count",
            "-created_at",
            "-id",
        )
        return list(ranked.values_list("id", flat=True)[:limit])

    @staticmethod
    def by_keywords(products, keywords):
        score = sum(
            (
                Case(
                    When(name__icontains=keyword, then=Value(2)),
                    When(brand__icontains=keyword, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                )
                for keyword in keywords
            ),
            Value(0),
        )
        return products.annotate(keyword_score=score).order_by("-keyword_score", "-created_at", "-id")
