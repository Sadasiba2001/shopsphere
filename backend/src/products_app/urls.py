from django.urls import path

from src.products_app.controllers.admin_product_controller import (
    AdminProductActivateController,
    AdminProductDeactivateController,
    AdminProductDetailController,
    AdminProductListController,
)
from src.products_app.controllers.catalog_controller import (
    ProductCollectionController,
    ProductDetailController,
    ProductSearchController,
)
from src.products_app.controllers.seller_product_controller import (
    SellerProductActivateController,
    SellerProductDeactivateController,
    SellerProductDetailController,
    SellerProductImageDetailController,
    SellerProductImageListController,
    SellerProductImageReplaceController,
    SellerProductListController,
    SellerProductRestoreController,
)
from src.products_app.controllers.variant_controller import (
    OptionChoicesController,
    SellerVariantActivateController,
    SellerVariantDeactivateController,
    SellerVariantDetailController,
    SellerVariantListController,
)

app_name = "products"

urlpatterns = [
    path("", ProductCollectionController.as_view(), name="collection"),
    path("search/", ProductSearchController.as_view(), name="search"),
    path("option-choices/", OptionChoicesController.as_view(), name="option-choices"),
    path("my/", SellerProductListController.as_view(), name="my-list"),
    path("my/<int:product_id>/", SellerProductDetailController.as_view(), name="my-detail"),
    path("my/<int:product_id>/activate/", SellerProductActivateController.as_view(), name="my-activate"),
    path("my/<int:product_id>/deactivate/", SellerProductDeactivateController.as_view(), name="my-deactivate"),
    path("my/<int:product_id>/restore/", SellerProductRestoreController.as_view(), name="my-restore"),
    path("my/<int:product_id>/images/", SellerProductImageListController.as_view(), name="my-images"),
    path(
        "my/<int:product_id>/images/<int:image_id>/",
        SellerProductImageDetailController.as_view(),
        name="my-image-detail",
    ),
    path(
        "my/<int:product_id>/images/<int:image_id>/replace/",
        SellerProductImageReplaceController.as_view(),
        name="my-image-replace",
    ),
    path("my/<int:product_id>/variants/", SellerVariantListController.as_view(), name="my-variants"),
    path(
        "my/<int:product_id>/variants/<int:variant_id>/",
        SellerVariantDetailController.as_view(),
        name="my-variant-detail",
    ),
    path(
        "my/<int:product_id>/variants/<int:variant_id>/activate/",
        SellerVariantActivateController.as_view(),
        name="my-variant-activate",
    ),
    path(
        "my/<int:product_id>/variants/<int:variant_id>/deactivate/",
        SellerVariantDeactivateController.as_view(),
        name="my-variant-deactivate",
    ),
    path("admin/", AdminProductListController.as_view(), name="admin-list"),
    path("admin/<int:product_id>/", AdminProductDetailController.as_view(), name="admin-detail"),
    path("admin/<int:product_id>/activate/", AdminProductActivateController.as_view(), name="admin-activate"),
    path("admin/<int:product_id>/deactivate/", AdminProductDeactivateController.as_view(), name="admin-deactivate"),
    path("<slug:slug>/", ProductDetailController.as_view(), name="detail"),
]
