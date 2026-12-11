from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from src.common.responses import success_response
from src.users_app.serializers.user_serializer import ProfileUpdateSerializer, UserProfileSerializer
from src.users_app.services.profile_service import ProfileService


class ProfileController(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success_response(
            "Profile retrieved successfully.",
            {"user": UserProfileSerializer(request.user).data},
        )

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = ProfileService().update_profile(request.user, serializer.validated_data)
        return success_response(
            "Profile updated successfully.",
            {"user": UserProfileSerializer(user).data},
        )
