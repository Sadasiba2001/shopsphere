from django.urls import path

from src.cart_app.controllers.cart_controller import (
    CartClearController,
    CartController,
    CartItemCollectionController,
    CartItemDetailController,
)
from src.cart_app.controllers.checkout_controller import CheckoutPreviewController

app_name = "cart"

urlpatterns = [
    path("cart/", CartController.as_view(), name="cart"),
    path("cart/items/", CartItemCollectionController.as_view(), name="items"),
    path("cart/items/<int:item_id>/", CartItemDetailController.as_view(), name="item-detail"),
    path("cart/clear/", CartClearController.as_view(), name="clear"),
    path("checkout/preview/", CheckoutPreviewController.as_view(), name="checkout-preview"),
]
