from django.urls import path

from src.coupons_app.controllers.admin_coupon_controller import (
    AdminCouponActivateController,
    AdminCouponCollectionController,
    AdminCouponDeactivateController,
    AdminCouponDetailController,
)

app_name = "coupons"

urlpatterns = [
    path("admin/", AdminCouponCollectionController.as_view(), name="admin-collection"),
    path("admin/<int:coupon_id>/", AdminCouponDetailController.as_view(), name="admin-detail"),
    path("admin/<int:coupon_id>/activate/", AdminCouponActivateController.as_view(), name="admin-activate"),
    path("admin/<int:coupon_id>/deactivate/", AdminCouponDeactivateController.as_view(), name="admin-deactivate"),
]
