from django.urls import path

from src.users_app.controllers.auth_controller import LoginController, TokenRefreshController
from src.users_app.controllers.password_controller import (
    ChangePasswordController,
    ForgotPasswordController,
    ResetPasswordController,
)
from src.users_app.controllers.profile_controller import ProfileController
from src.users_app.controllers.registration_controller import (
    CustomerRegistrationController,
    SellerRegistrationController,
)

app_name = "users"

urlpatterns = [
    path("register/customer/", CustomerRegistrationController.as_view(), name="register-customer"),
    path("register/seller/", SellerRegistrationController.as_view(), name="register-seller"),
    path("login/", LoginController.as_view(), name="login"),
    path("token/refresh/", TokenRefreshController.as_view(), name="token-refresh"),
    path("me/", ProfileController.as_view(), name="me"),
    path("change-password/", ChangePasswordController.as_view(), name="change-password"),
    path("forgot-password/", ForgotPasswordController.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordController.as_view(), name="reset-password"),
]
