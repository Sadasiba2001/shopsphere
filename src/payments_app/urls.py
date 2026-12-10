from django.urls import path

from src.payments_app.controllers.admin_payment_controller import (
    AdminPaymentDetailController,
    AdminPaymentListController,
    AdminPaymentSyncController,
    AdminRefundCreateController,
    AdminRefundRetryController,
    AdminRefundSyncController,
)
from src.payments_app.controllers.webhook_controller import RazorpayWebhookController

app_name = "payments"

urlpatterns = [
    path("webhook/razorpay/", RazorpayWebhookController.as_view(), name="razorpay-webhook"),
    path("admin/", AdminPaymentListController.as_view(), name="admin-list"),
    path("admin/<int:payment_id>/", AdminPaymentDetailController.as_view(), name="admin-detail"),
    path("admin/<int:payment_id>/sync/", AdminPaymentSyncController.as_view(), name="admin-sync"),
    path("admin/refunds/", AdminRefundCreateController.as_view(), name="admin-refunds"),
    path("admin/refunds/<int:refund_id>/retry/", AdminRefundRetryController.as_view(), name="admin-refund-retry"),
    path("admin/refunds/<int:refund_id>/sync/", AdminRefundSyncController.as_view(), name="admin-refund-sync"),
]
