from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from src.common.responses import success_response
from src.common.throttling import email_throttle
from src.users_app.serializers.auth_serializer import LoginSerializer, TokenRefreshSerializer
from src.users_app.serializers.user_serializer import UserProfileSerializer
from src.users_app.services.auth_service import AuthService


class LoginController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "login"
    throttle_classes = [ScopedRateThrottle, email_throttle("login_email")]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, tokens = AuthService().login(**serializer.validated_data)
        return success_response(
            "Login successful.",
            {"user": UserProfileSerializer(user).data, "tokens": tokens},
        )


class TokenRefreshController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        access_token = AuthService().refresh_access_token(serializer.validated_data["refresh"])
        return success_response("Token refreshed successfully.", {"access": access_token})
