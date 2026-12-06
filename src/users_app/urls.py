from django.urls import path
from src.users_app.controllers.user_controller import UserController

urlpatterns = [
    path("register/", UserController.as_view(), name="user-register"),
]