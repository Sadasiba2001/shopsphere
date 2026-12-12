from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from src.common.controller_responses import validated_body
from src.common.responses import success_response
from src.common.throttling import client_throttle
from src.users_app.serializers.auth_serializer import GoogleLinkSerializer, GoogleTokenSerializer
from src.users_app.serializers.user_serializer import UserProfileSerializer
from src.users_app.services.google_auth_service import GoogleAuthService


class GoogleLoginController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "google_login"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        data = validated_body(GoogleTokenSerializer, request)
        result = GoogleAuthService().sign_in(data["id_token"])
        return success_response(
            "Account created with Google." if result.created else "Login successful.",
            {"user": UserProfileSerializer(result.user).data, "tokens": result.tokens, "created": result.created},
            status.HTTP_201_CREATED if result.created else status.HTTP_200_OK,
        )


class GoogleAccountController(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [client_throttle("google_link", methods=("POST",))]

    def get(self, request):
        linked = GoogleAuthService().is_linked(request.user)
        return success_response("Google connection retrieved successfully.", {"google": {"connected": linked}})

    def post(self, request):
        data = validated_body(GoogleLinkSerializer, request)
        GoogleAuthService().link(request.user, data["id_token"], data["password"])
        return success_response("Google account connected.", {"google": {"connected": True}})
