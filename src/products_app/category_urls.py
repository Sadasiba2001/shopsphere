from django.urls import path

from src.products_app.controllers.catalog_controller import CategoryProductListController
from src.products_app.controllers.category_controller import (
    AdminCategoryBulkController,
    AdminCategoryCollectionController,
    AdminCategoryDetailController,
    CategoryListController,
)

app_name = "categories"

urlpatterns = [
    path("", CategoryListController.as_view(), name="list"),
    path("admin/", AdminCategoryCollectionController.as_view(), name="admin-collection"),
    path("admin/bulk/", AdminCategoryBulkController.as_view(), name="admin-bulk"),
    path("admin/<int:category_id>/", AdminCategoryDetailController.as_view(), name="admin-detail"),
    path("<slug:slug>/products/", CategoryProductListController.as_view(), name="products"),
]
