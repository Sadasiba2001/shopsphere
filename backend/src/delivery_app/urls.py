from django.urls import path

from src.delivery_app.controllers.admin_delivery_pricing_controller import AdminDeliveryPricingController

app_name = "delivery"

urlpatterns = [
    path("admin/pricing/", AdminDeliveryPricingController.as_view(), name="admin-pricing"),
]
