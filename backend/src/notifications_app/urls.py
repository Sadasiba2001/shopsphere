from django.urls import path

from src.notifications_app.controllers.admin_email_queue_controller import (
    AdminDeadLetterController,
    AdminEmailQueueController,
)

app_name = "notifications"

urlpatterns = [
    path("admin/email-queue/", AdminEmailQueueController.as_view(), name="admin-email-queue"),
    path("admin/email-queue/dead-letters/", AdminDeadLetterController.as_view(), name="admin-dead-letters"),
]
