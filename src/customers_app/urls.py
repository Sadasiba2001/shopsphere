from django.urls import path

from src.customers_app.controllers.address_controller import (
    AddressCollectionController,
    AddressDetailController,
    AddressSetDefaultController,
)

app_name = "addresses"

urlpatterns = [
    path("", AddressCollectionController.as_view(), name="list"),
    path("<int:address_id>/", AddressDetailController.as_view(), name="detail"),
    path("<int:address_id>/set-default/", AddressSetDefaultController.as_view(), name="set-default"),
]
