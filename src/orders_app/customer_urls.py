from django.urls import path

from src.orders_app.controllers.customer_order_controller import (
    CustomerOrderCancelController,
    CustomerOrderCollectionController,
    CustomerOrderDetailController,
    CustomerOrderItemCancelController,
    CustomerOrderTrackingController,
)

app_name = "customer-orders"

urlpatterns = [
    path("", CustomerOrderCollectionController.as_view(), name="collection"),
    path("<int:order_id>/", CustomerOrderDetailController.as_view(), name="detail"),
    path("<int:order_id>/cancel/", CustomerOrderCancelController.as_view(), name="cancel"),
    path(
        "<int:order_id>/items/<int:item_id>/cancel/",
        CustomerOrderItemCancelController.as_view(),
        name="item-cancel",
    ),
    path("<int:order_id>/tracking/", CustomerOrderTrackingController.as_view(), name="tracking"),
]
