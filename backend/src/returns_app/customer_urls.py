from django.urls import path

from src.returns_app.controllers.customer_return_controller import (
    CustomerOrderReturnsController,
    CustomerReturnCancelController,
    CustomerReturnCollectionController,
    CustomerReturnDetailController,
)

app_name = "customer-returns"

urlpatterns = [
    path("", CustomerReturnCollectionController.as_view(), name="collection"),
    path("order/<int:order_id>/", CustomerOrderReturnsController.as_view(), name="order"),
    path("<int:return_id>/", CustomerReturnDetailController.as_view(), name="detail"),
    path("<int:return_id>/cancel/", CustomerReturnCancelController.as_view(), name="cancel"),
]
