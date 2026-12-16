from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('src.users_app.urls')),
    path('api/shops/<slug:slug>/products/', include('src.products_app.shop_product_urls')),
    path('api/shops/', include('src.shops_app.urls')),
    path('api/products/<slug:slug>/reviews/', include('src.reviews_app.product_review_urls')),
    path('api/products/', include('src.products_app.urls')),
    path('api/categories/', include('src.products_app.category_urls')),
    path('api/catalog/', include('src.products_app.catalog_urls')),
    path('api/inventory/', include('src.inventory_app.urls')),
    path('api/customer/addresses/', include('src.customers_app.urls')),
    path('api/customer/orders/', include('src.orders_app.customer_urls')),
    path('api/customer/payments/', include('src.payments_app.customer_urls')),
    path('api/customer/returns/', include('src.returns_app.customer_urls')),
    path('api/customer/reviews/', include('src.reviews_app.customer_urls')),
    path('api/customer/wishlist/', include('src.wishlist_app.urls')),
    path('api/customer/', include('src.cart_app.urls')),
    path('api/orders/', include('src.orders_app.urls')),
    path('api/coupons/', include('src.coupons_app.urls')),
    path('api/delivery/', include('src.delivery_app.urls')),
    path('api/returns/', include('src.returns_app.urls')),
    path('api/reviews/', include('src.reviews_app.urls')),
    path('api/payments/', include('src.payments_app.urls')),
    path('api/notifications/', include('src.notifications_app.urls')),
    path('api/ai/', include('src.ai_app.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
