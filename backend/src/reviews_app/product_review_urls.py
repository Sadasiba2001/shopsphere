from django.urls import path

from src.reviews_app.controllers.review_listing_controller import ProductReviewListController

app_name = "product-reviews"

urlpatterns = [
    path("", ProductReviewListController.as_view(), name="list"),
]
