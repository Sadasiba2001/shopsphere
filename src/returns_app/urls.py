from django.urls import path

from src.returns_app.controllers.admin_return_controller import (
    AdminReturnApproveController,
    AdminReturnCompleteController,
    AdminReturnDetailController,
    AdminReturnListController,
    AdminReturnRefundController,
    AdminReturnRejectController,
)
from src.returns_app.controllers.seller_return_controller import (
    SellerReturnAcceptController,
    SellerReturnDetailController,
    SellerReturnListController,
    SellerReturnRejectController,
)

app_name = "returns"

urlpatterns = [
    path("seller/", SellerReturnListController.as_view(), name="seller-list"),
    path("seller/<int:return_id>/", SellerReturnDetailController.as_view(), name="seller-detail"),
    path("seller/<int:return_id>/accept/", SellerReturnAcceptController.as_view(), name="seller-accept"),
    path("seller/<int:return_id>/reject/", SellerReturnRejectController.as_view(), name="seller-reject"),
    path("admin/", AdminReturnListController.as_view(), name="admin-list"),
    path("admin/<int:return_id>/", AdminReturnDetailController.as_view(), name="admin-detail"),
    path("admin/<int:return_id>/approve/", AdminReturnApproveController.as_view(), name="admin-approve"),
    path("admin/<int:return_id>/reject/", AdminReturnRejectController.as_view(), name="admin-reject"),
    path("admin/<int:return_id>/complete/", AdminReturnCompleteController.as_view(), name="admin-complete"),
    path("admin/<int:return_id>/refund/", AdminReturnRefundController.as_view(), name="admin-refund"),
]
