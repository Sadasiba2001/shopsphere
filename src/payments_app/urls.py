from django.urls import path

from src.payments_app.controllers.admin_payment_controller import (
    AdminPaymentDetailController,
    AdminPaymentListController,
    AdminRefundCreateController,
)
from src.payments_app.controllers.webhook_controller import RazorpayWebhookController

app_name = "payments"

urlpatterns = [
    path("webhook/razorpay/", RazorpayWebhookController.as_view(), name="razorpay-webhook"),
    path("admin/", AdminPaymentListController.as_view(), name="admin-list"),
    path("admin/<int:payment_id>/", AdminPaymentDetailController.as_view(), name="admin-detail"),
    path("admin/refunds/", AdminRefundCreateController.as_view(), name="admin-refunds"),
]
