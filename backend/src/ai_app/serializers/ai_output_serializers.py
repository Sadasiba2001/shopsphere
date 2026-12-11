from decimal import Decimal

from rest_framework import serializers

SORT_CHOICES = ("relevance", "price_low", "price_high", "newest")
SENTIMENT_CHOICES = ("positive", "mixed", "negative")
MAX_KEYWORDS = 6
MAX_PRICE = Decimal("9999999999.99")


def trim_text(value, limit):
    if not isinstance(value, str) or len(value) <= limit:
        return value
    cut = value[:limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:") + "…"


class TrimmedTextMixin:
    text_limits = {}

    def to_internal_value(self, data):
        if isinstance(data, dict):
            data = {**data, **{
                key: trim_text(data[key], limit) for key, limit in self.text_limits.items() if key in data
            }}
        return super().to_internal_value(data)


def text_list(max_items, max_length, allow_blank=False):
    return serializers.ListField(
        child=serializers.CharField(max_length=max_length, allow_blank=allow_blank),
        max_length=max_items,
        required=False,
        default=list,
    )


class SearchIntentOutputSerializer(serializers.Serializer):
    keywords = text_list(MAX_KEYWORDS * 2, 60, allow_blank=True)
    category_id = serializers.IntegerField(required=False, allow_null=True, min_value=1, default=None)
    brand = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=100, default=None)
    min_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal(0), max_value=MAX_PRICE,
        required=False, allow_null=True, default=None,
    )
    max_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal(0), max_value=MAX_PRICE,
        required=False, allow_null=True, default=None,
    )
    in_stock_only = serializers.BooleanField(required=False, default=False)
    sort = serializers.ChoiceField(choices=SORT_CHOICES, required=False, default="relevance")

    def to_internal_value(self, data):
        if isinstance(data, dict):
            data = {
                **data,
                "keywords": data.get("keywords") or [],
                "sort": data.get("sort") if data.get("sort") in SORT_CHOICES else "relevance",
                **{key: self._rounded(data.get(key)) for key in ("min_price", "max_price")},
            }
        return super().to_internal_value(data)

    @staticmethod
    def _rounded(value):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return round(value, 2)
        return value


class AssistantReplyOutputSerializer(TrimmedTextMixin, serializers.Serializer):
    text_limits = {"reply": 1500}
    reply = serializers.CharField(max_length=1500)
    recommended_product_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        max_length=10,
        required=False,
        default=list,
    )


class DescriptionOutputSerializer(TrimmedTextMixin, serializers.Serializer):
    text_limits = {"short_description": 300, "description": 3000}
    short_description = serializers.CharField(max_length=300)
    description = serializers.CharField(max_length=3000)
    highlights = serializers.ListField(
        child=serializers.CharField(max_length=200),
        min_length=1,
        max_length=8,
    )


class ReviewSummaryOutputSerializer(TrimmedTextMixin, serializers.Serializer):
    text_limits = {"summary": 600}
    sentiment = serializers.ChoiceField(choices=SENTIMENT_CHOICES)
    positives = text_list(5, 200)
    negatives = text_list(5, 200)
    characteristics = text_list(6, 100)
    summary = serializers.CharField(max_length=600)


class RecommendationExplanationOutputSerializer(TrimmedTextMixin, serializers.Serializer):
    text_limits = {"explanation": 600}
    explanation = serializers.CharField(max_length=600)


class InsightOutputSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    detail = serializers.CharField(max_length=500)


class BusinessInsightsOutputSerializer(TrimmedTextMixin, serializers.Serializer):
    text_limits = {"headline": 300}
    headline = serializers.CharField(max_length=300)
    insights = serializers.ListField(child=InsightOutputSerializer(), max_length=5, required=False, default=list)
    risks = text_list(3, 300)
    suggested_actions = text_list(3, 300)
