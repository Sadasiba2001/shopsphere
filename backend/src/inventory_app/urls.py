from django.urls import path

from src.inventory_app.controllers.admin_inventory_controller import (
    AdminInventoryDetailController,
    AdminInventoryListController,
    AdminLowStockController,
    AdminMovementListController,
    AdminProductMovementListController,
    AdminStockAdjustController,
)
from src.inventory_app.controllers.seller_inventory_controller import (
    SellerInventoryDetailController,
    SellerInventoryListController,
    SellerLowStockController,
    SellerMovementListController,
    SellerStockAdjustController,
    SellerStockInController,
    SellerStockOutController,
)

app_name = "inventory"

urlpatterns = [
    path("my/", SellerInventoryListController.as_view(), name="my-list"),
    path("my/low-stock/", SellerLowStockController.as_view(), name="my-low-stock"),
    path("my/<int:product_id>/", SellerInventoryDetailController.as_view(), name="my-detail"),
    path("my/<int:product_id>/stock-in/", SellerStockInController.as_view(), name="my-stock-in"),
    path("my/<int:product_id>/stock-out/", SellerStockOutController.as_view(), name="my-stock-out"),
    path("my/<int:product_id>/adjust/", SellerStockAdjustController.as_view(), name="my-adjust"),
    path("my/<int:product_id>/movements/", SellerMovementListController.as_view(), name="my-movements"),
    path("admin/", AdminInventoryListController.as_view(), name="admin-list"),
    path("admin/low-stock/", AdminLowStockController.as_view(), name="admin-low-stock"),
    path("admin/movements/", AdminMovementListController.as_view(), name="admin-movements"),
    path("admin/<int:product_id>/", AdminInventoryDetailController.as_view(), name="admin-detail"),
    path("admin/<int:product_id>/adjust/", AdminStockAdjustController.as_view(), name="admin-adjust"),
    path(
        "admin/<int:product_id>/movements/",
        AdminProductMovementListController.as_view(),
        name="admin-product-movements",
    ),
]
