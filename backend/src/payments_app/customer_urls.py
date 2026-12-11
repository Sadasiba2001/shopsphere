from django.urls import path

from src.payments_app.controllers.customer_payment_controller import (
    CustomerPaymentDetailController,
    CustomerPaymentFailureController,
    CustomerPaymentInitiateController,
    CustomerPaymentListController,
    CustomerPaymentSyncController,
    CustomerPaymentVerifyController,
)

app_name = "customer-payments"

urlpatterns = [
    path("", CustomerPaymentListController.as_view(), name="list"),
    path("<int:payment_id>/", CustomerPaymentDetailController.as_view(), name="detail"),
    path("<int:payment_id>/sync/", CustomerPaymentSyncController.as_view(), name="sync"),
    path("initiate/", CustomerPaymentInitiateController.as_view(), name="initiate"),
    path("verify/", CustomerPaymentVerifyController.as_view(), name="verify"),
    path("failure/", CustomerPaymentFailureController.as_view(), name="failure"),
]
