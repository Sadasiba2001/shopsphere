from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from src.common.responses import success_response
from src.common.throttling import client_throttle, email_throttle
from src.users_app.serializers.password_serializer import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
)
from src.users_app.services.password_reset_service import PasswordResetService
from src.users_app.services.password_service import PasswordService

FORGOT_PASSWORD_MESSAGE = "If an account exists for this email, a password reset link has been sent."


class ChangePasswordController(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [client_throttle("change_password")]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        PasswordService().change_password(request.user, **serializer.validated_data)
        return success_response("Password changed successfully. Please log in again.")


class ForgotPasswordController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "password_reset"
    throttle_classes = [ScopedRateThrottle, email_throttle("password_reset_email")]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PasswordResetService().request_reset(serializer.validated_data["email"])
        return success_response(FORGOT_PASSWORD_MESSAGE)


class ResetPasswordController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "password_reset_confirm"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PasswordResetService().reset_password(**serializer.validated_data)
        return success_response("Password has been reset successfully.")
