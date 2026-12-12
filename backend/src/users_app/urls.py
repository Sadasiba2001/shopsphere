from django.urls import path

from src.users_app.controllers.account_deletion_controller import (
    AdminAccountDeletionController,
    AdminAccountDeletionListController,
    OwnAccountDeletionController,
)
from src.users_app.controllers.auth_controller import LoginController, TokenRefreshController
from src.users_app.controllers.google_auth_controller import GoogleAccountController, GoogleLoginController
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
from src.users_app.controllers.user_admin_controller import (
    AdminUserDetailController,
    AdminUserListController,
    DeactivateUserController,
    ReactivateUserController,
    SuspendUserController,
)

app_name = "users"

urlpatterns = [
    path("register/customer/", CustomerRegistrationController.as_view(), name="register-customer"),
    path("register/seller/", SellerRegistrationController.as_view(), name="register-seller"),
    path("login/", LoginController.as_view(), name="login"),
    path("login/google/", GoogleLoginController.as_view(), name="login-google"),
    path("token/refresh/", TokenRefreshController.as_view(), name="token-refresh"),
    path("me/", ProfileController.as_view(), name="me"),
    path("me/deletion/", OwnAccountDeletionController.as_view(), name="me-deletion"),
    path("me/google/", GoogleAccountController.as_view(), name="me-google"),
    path("change-password/", ChangePasswordController.as_view(), name="change-password"),
    path("forgot-password/", ForgotPasswordController.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordController.as_view(), name="reset-password"),
    path("admin/", AdminUserListController.as_view(), name="admin-list"),
    path("admin/deletions/", AdminAccountDeletionListController.as_view(), name="admin-deletions"),
    path("admin/<int:user_id>/", AdminUserDetailController.as_view(), name="admin-detail"),
    path("admin/<int:user_id>/suspend/", SuspendUserController.as_view(), name="admin-suspend"),
    path("admin/<int:user_id>/deactivate/", DeactivateUserController.as_view(), name="admin-deactivate"),
    path("admin/<int:user_id>/reactivate/", ReactivateUserController.as_view(), name="admin-reactivate"),
    path("admin/<int:user_id>/deletion/", AdminAccountDeletionController.as_view(), name="admin-deletion"),
]
