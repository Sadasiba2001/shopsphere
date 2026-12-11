from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.reviews_app.serializers.review_serializer import (
    AdminReviewListQuerySerializer,
    AdminReviewSerializer,
    ReviewActivateSerializer,
    ReviewDeactivateSerializer,
)
from src.reviews_app.services.review_moderation_service import ReviewModerationService
from src.users_app.permissions import IsAdmin


class AdminReviewListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminReviewListQuerySerializer, request)
        reviews = ReviewModerationService().list_reviews(filters)
        return paginated_response(request, self, reviews, AdminReviewSerializer, "Reviews retrieved successfully.")


class AdminReviewDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, review_id):
        review = ReviewModerationService().get_review(review_id)
        return item_response(request, "review", review, AdminReviewSerializer, "Review retrieved successfully.")


class AdminReviewModerationController(APIView):
    permission_classes = [IsAdmin]
    is_active = None
    body_serializer = None
    success_message = None

    def post(self, request, review_id):
        data = validated_body(self.body_serializer, request)
        review = ReviewModerationService().set_active(request.user, review_id, self.is_active, data["reason"])
        return item_response(request, "review", review, AdminReviewSerializer, self.success_message)


class AdminReviewActivateController(AdminReviewModerationController):
    is_active = True
    body_serializer = ReviewActivateSerializer
    success_message = "Review activated."


class AdminReviewDeactivateController(AdminReviewModerationController):
    is_active = False
    body_serializer = ReviewDeactivateSerializer
    success_message = "Review deactivated."
