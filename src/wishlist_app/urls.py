from django.urls import path

from src.wishlist_app.controllers.wishlist_controller import (
    WishlistController,
    WishlistItemController,
    WishlistProductIdsController,
)

app_name = "wishlist"

urlpatterns = [
    path("", WishlistController.as_view(), name="collection"),
    path("product-ids/", WishlistProductIdsController.as_view(), name="product-ids"),
    path("<int:product_id>/", WishlistItemController.as_view(), name="item"),
]
