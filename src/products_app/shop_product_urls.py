from django.urls import path

from src.products_app.controllers.catalog_controller import ShopProductListController

app_name = "shop_products"

urlpatterns = [
    path("", ShopProductListController.as_view(), name="list"),
]
