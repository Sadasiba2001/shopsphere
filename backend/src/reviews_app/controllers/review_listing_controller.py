from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.controller_responses import paginated_response, validated_query
from src.reviews_app.serializers.review_serializer import (
    ReviewListQuerySerializer,
    ReviewSerializer,
    SellerReviewSerializer,
)
from src.reviews_app.services.review_listing_service import ReviewListingService
from src.users_app.permissions import IsSeller

REVIEWS_RETRIEVED_MESSAGE = "Reviews retrieved successfully."


class ProductReviewListController(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        reviews = ReviewListingService().list_product_reviews(slug)
        return paginated_response(request, self, reviews, ReviewSerializer, REVIEWS_RETRIEVED_MESSAGE)


class SellerReviewListController(APIView):
    permission_classes = [IsSeller]

    def get(self, request):
        filters = validated_query(ReviewListQuerySerializer, request)
        reviews = ReviewListingService().list_shop_reviews(request.user, filters)
        return paginated_response(request, self, reviews, SellerReviewSerializer, REVIEWS_RETRIEVED_MESSAGE)
