from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('src.users_app.urls')),
    path('api/shops/', include('src.shops_app.urls')),
]
