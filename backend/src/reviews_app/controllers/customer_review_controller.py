from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body
from src.common.responses import success_response
from src.common.throttling import client_throttle
from src.reviews_app.serializers.review_serializer import (
    CustomerReviewSerializer,
    ReviewCreateSerializer,
    ReviewUpdateSerializer,
)
from src.reviews_app.services.customer_review_service import CustomerReviewService
from src.users_app.permissions import IsCustomer


class CustomerReviewCollectionController(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [client_throttle("review_write", methods=("POST",))]

    def get(self, request):
        reviews = CustomerReviewService().list_my_reviews(request.user)
        return paginated_response(request, self, reviews, CustomerReviewSerializer, "Reviews retrieved successfully.")

    def post(self, request):
        data = validated_body(ReviewCreateSerializer, request)
        review = CustomerReviewService().create_review(request.user, **data)
        return item_response(
            request,
            "review",
            review,
            CustomerReviewSerializer,
            "Review added.",
            status.HTTP_201_CREATED,
        )


class CustomerReviewDetailController(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [client_throttle("review_write", methods=("PATCH",))]

    def patch(self, request, review_id):
        changes = validated_body(ReviewUpdateSerializer, request)
        review = CustomerReviewService().update_review(request.user, review_id, changes)
        return item_response(request, "review", review, CustomerReviewSerializer, "Review updated.")

    def delete(self, request, review_id):
        CustomerReviewService().delete_review(request.user, review_id)
        return success_response("Review deleted.")


class CustomerProductReviewStatusController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, product_id):
        review_status = CustomerReviewService().get_status_for_product(request.user, product_id)
        review = review_status["review"]
        return success_response(
            "Review status retrieved successfully.",
            {
                "can_review": review_status["can_review"],
                "review": None if review is None else CustomerReviewSerializer(review).data,
            },
        )
