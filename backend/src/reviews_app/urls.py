from django.urls import path

from src.reviews_app.controllers.admin_review_controller import (
    AdminReviewActivateController,
    AdminReviewDeactivateController,
    AdminReviewDetailController,
    AdminReviewListController,
)
from src.reviews_app.controllers.review_listing_controller import SellerReviewListController

app_name = "reviews"

urlpatterns = [
    path("seller/", SellerReviewListController.as_view(), name="seller-list"),
    path("admin/", AdminReviewListController.as_view(), name="admin-list"),
    path("admin/<int:review_id>/", AdminReviewDetailController.as_view(), name="admin-detail"),
    path("admin/<int:review_id>/activate/", AdminReviewActivateController.as_view(), name="admin-activate"),
    path("admin/<int:review_id>/deactivate/", AdminReviewDeactivateController.as_view(), name="admin-deactivate"),
]
