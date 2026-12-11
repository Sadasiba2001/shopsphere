from rest_framework import serializers

from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.products_app.models import Product
from src.reviews_app.models import MAX_RATING, MIN_RATING, ProductReview, ReviewModeration
from src.reviews_app.repositories.review_repository import ORDERINGS

RATING_OPTIONS = {"min_value": MIN_RATING, "max_value": MAX_RATING}


class ReviewUpdateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    rating = serializers.IntegerField(required=False, **RATING_OPTIONS)
    title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    comment = serializers.CharField(max_length=2000, required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide at least one review field to update.")
        return attrs


class ReviewCreateSerializer(ReviewUpdateSerializer):
    product_id = serializers.IntegerField(min_value=1)
    rating = serializers.IntegerField(**RATING_OPTIONS)


class ReviewListQuerySerializer(serializers.Serializer):
    product = serializers.IntegerField(required=False, min_value=1)
    rating = serializers.IntegerField(required=False, **RATING_OPTIONS)
    ordering = ordering_field(ORDERINGS)


class AdminReviewListQuerySerializer(ReviewListQuerySerializer):
    search = serializers.CharField(required=False, max_length=100)
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)


class ReviewDeactivateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class ReviewActivateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class ReviewedProductSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = ("id", "name", "slug")
        read_only_fields = fields


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = ("id", "author", "rating", "title", "comment", "created_at", "updated_at")
        read_only_fields = fields

    def get_author(self, review):
        last_initial = review.customer.last_name[:1]
        return f"{review.customer.first_name} {last_initial}.".strip() if last_initial else review.customer.first_name


class SellerReviewSerializer(ReviewSerializer):
    product = ReviewedProductSerializer(read_only=True)

    class Meta(ReviewSerializer.Meta):
        fields = (*ReviewSerializer.Meta.fields, "product")
        read_only_fields = fields


class CustomerReviewSerializer(SellerReviewSerializer):

    class Meta(SellerReviewSerializer.Meta):
        fields = (*SellerReviewSerializer.Meta.fields, "is_active")
        read_only_fields = fields


class ReviewModerationSerializer(serializers.ModelSerializer):
    moderated_by = serializers.SerializerMethodField()

    class Meta:
        model = ReviewModeration
        fields = ("id", "is_active", "reason", "moderated_by", "created_at")
        read_only_fields = fields

    def get_moderated_by(self, moderation):
        admin = moderation.moderated_by
        return None if admin is None else {"id": admin.id, "email": admin.email}


class AdminReviewSerializer(CustomerReviewSerializer):
    customer = serializers.SerializerMethodField()
    shop = serializers.SerializerMethodField()
    moderations = ReviewModerationSerializer(many=True, read_only=True)

    class Meta(CustomerReviewSerializer.Meta):
        fields = (*CustomerReviewSerializer.Meta.fields, "customer", "shop", "moderations")
        read_only_fields = fields

    def get_customer(self, review):
        return {"id": review.customer_id, "email": review.customer.email}

    def get_shop(self, review):
        return {"id": review.product.shop_id, "name": review.product.shop.name}
