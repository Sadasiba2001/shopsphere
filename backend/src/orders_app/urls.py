from django.urls import path

from src.orders_app.controllers.admin_order_controller import AdminOrderDetailController, AdminOrderListController
from src.orders_app.controllers.seller_order_controller import (
    SellerOrderCancelController,
    SellerOrderDetailController,
    SellerOrderListController,
    SellerOrderTransitionController,
)
from src.orders_app.services.order_status_policy import SELLER_TRANSITIONS

app_name = "orders"

urlpatterns = [
    path("seller/", SellerOrderListController.as_view(), name="seller-list"),
    path("seller/<int:order_id>/", SellerOrderDetailController.as_view(), name="seller-detail"),
    path("seller/<int:order_id>/cancel/", SellerOrderCancelController.as_view(), name="seller-cancel"),
    *[
        path(
            f"seller/<int:order_id>/{action}/",
            SellerOrderTransitionController.as_view(order_action=action),
            name=f"seller-{action}",
        )
        for action in SELLER_TRANSITIONS
    ],
    path("admin/", AdminOrderListController.as_view(), name="admin-list"),
    path("admin/<int:order_id>/", AdminOrderDetailController.as_view(), name="admin-detail"),
]
