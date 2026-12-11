from rest_framework import serializers

from src.common.serializers import RejectUnknownFieldsMixin

WRITING_STYLES = ("professional", "friendly", "premium", "minimal")
INSIGHT_FOCUS_AREAS = ("sales", "orders", "products", "categories", "shops", "inventory")
MAX_REFERENCED_PRODUCTS = 5
MAX_SPECIFICATIONS = 25


class ShoppingAssistantRequestSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    message = serializers.CharField(max_length=500)
    product_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        max_length=MAX_REFERENCED_PRODUCTS,
        required=False,
        default=list,
    )


class AiProductSearchRequestSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    query = serializers.CharField(max_length=300)


class RecommendationQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=20, default=10)
    explain = serializers.BooleanField(default=False)


class SpecificationSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    value = serializers.CharField(max_length=200)


class ProductDescriptionRequestSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    product_id = serializers.IntegerField(required=False, min_value=1)
    name = serializers.CharField(required=False, max_length=200)
    category = serializers.IntegerField(required=False, min_value=1)
    brand = serializers.CharField(required=False, allow_blank=True, max_length=100)
    details = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    specifications = SpecificationSerializer(many=True, required=False, max_length=MAX_SPECIFICATIONS)
    audience = serializers.CharField(required=False, allow_blank=True, max_length=200)
    style = serializers.ChoiceField(choices=WRITING_STYLES, default="professional")

    def validate(self, attrs):
        if attrs.get("product_id") is None and not attrs.get("name"):
            raise serializers.ValidationError({"name": ["Give a product name or a product_id."]})
        return attrs


class BusinessInsightsRequestSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    period_days = serializers.IntegerField(min_value=1, max_value=365, default=30)
    focus = serializers.ListField(
        child=serializers.ChoiceField(choices=INSIGHT_FOCUS_AREAS),
        max_length=len(INSIGHT_FOCUS_AREAS),
        required=False,
        default=lambda: list(INSIGHT_FOCUS_AREAS),
    )
