from django.urls import path

from src.products_app.controllers.catalog_controller import CategoryProductListController
from src.products_app.controllers.category_controller import (
    AdminCategoryBulkController,
    AdminCategoryBulkDeleteController,
    AdminCategoryCollectionController,
    AdminCategoryDetailController,
    AdminCategoryProductMoveController,
    AdminCategoryTreeController,
    CategoryDetailController,
    CategoryListController,
)

app_name = "categories"

urlpatterns = [
    path("", CategoryListController.as_view(), name="list"),
    path("admin/", AdminCategoryCollectionController.as_view(), name="admin-collection"),
    path("admin/bulk/", AdminCategoryBulkController.as_view(), name="admin-bulk"),
    path("admin/bulk-delete/", AdminCategoryBulkDeleteController.as_view(), name="admin-bulk-delete"),
    path("admin/tree/", AdminCategoryTreeController.as_view(), name="admin-tree"),
    path("admin/<int:category_id>/", AdminCategoryDetailController.as_view(), name="admin-detail"),
    path(
        "admin/<int:category_id>/move-products/",
        AdminCategoryProductMoveController.as_view(),
        name="admin-move-products",
    ),
    path("<slug:slug>/", CategoryDetailController.as_view(), name="detail"),
    path("<slug:slug>/products/", CategoryProductListController.as_view(), name="products"),
]
