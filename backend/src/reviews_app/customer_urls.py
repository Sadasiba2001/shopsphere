from django.urls import path

from src.reviews_app.controllers.customer_review_controller import (
    CustomerProductReviewStatusController,
    CustomerReviewCollectionController,
    CustomerReviewDetailController,
)

app_name = "customer-reviews"

urlpatterns = [
    path("", CustomerReviewCollectionController.as_view(), name="collection"),
    path("<int:review_id>/", CustomerReviewDetailController.as_view(), name="detail"),
    path("product/<int:product_id>/", CustomerProductReviewStatusController.as_view(), name="product-status"),
]
