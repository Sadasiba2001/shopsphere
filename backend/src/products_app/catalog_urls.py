from django.urls import path

from src.products_app.controllers.home_catalog_controller import HomeCatalogController

app_name = "catalog"

urlpatterns = [
    path("home/", HomeCatalogController.as_view(), name="home"),
]
