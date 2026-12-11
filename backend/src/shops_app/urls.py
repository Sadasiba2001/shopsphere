from django.urls import path

from src.shops_app.controllers.admin_shop_controller import (
    AdminShopDetailController,
    AdminShopListController,
    ApproveShopController,
    ReactivateShopController,
    RejectShopController,
    SuspendShopController,
)
from src.shops_app.controllers.seller_shop_controller import (
    MyShopController,
    MyShopResubmitController,
    MyShopSubmitController,
    ShopCreateController,
)

app_name = "shops"

urlpatterns = [
    path("", ShopCreateController.as_view(), name="create"),
    path("me/", MyShopController.as_view(), name="my-shop"),
    path("me/submit/", MyShopSubmitController.as_view(), name="submit"),
    path("me/resubmit/", MyShopResubmitController.as_view(), name="resubmit"),
    path("admin/", AdminShopListController.as_view(), name="admin-list"),
    path("admin/<int:shop_id>/", AdminShopDetailController.as_view(), name="admin-detail"),
    path("admin/<int:shop_id>/approve/", ApproveShopController.as_view(), name="admin-approve"),
    path("admin/<int:shop_id>/reject/", RejectShopController.as_view(), name="admin-reject"),
    path("admin/<int:shop_id>/suspend/", SuspendShopController.as_view(), name="admin-suspend"),
    path("admin/<int:shop_id>/reactivate/", ReactivateShopController.as_view(), name="admin-reactivate"),
]
