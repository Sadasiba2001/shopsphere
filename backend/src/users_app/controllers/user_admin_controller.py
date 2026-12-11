from rest_framework.views import APIView

from src.common.controller_responses import paginated_response, validated_body, validated_query
from src.common.responses import success_response
from src.users_app.permissions import IsAdmin
from src.users_app.serializers.user_admin_serializer import (
    AccountReasonSerializer,
    AdminUserListQuerySerializer,
    AdminUserSerializer,
    ReactivateAccountSerializer,
    UserAdminActionSerializer,
)
from src.users_app.services.user_admin_service import UserAdminService


def admin_user_response(message, service, user):
    return success_response(
        message,
        {
            "user": AdminUserSerializer(user).data,
            "actions": UserAdminActionSerializer(service.list_actions(user.id), many=True).data,
        },
    )


class AdminUserListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AdminUserListQuerySerializer, request)
        users = UserAdminService().list_users(filters)
        return paginated_response(request, self, users, AdminUserSerializer, "Users retrieved successfully.")


class AdminUserDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, user_id):
        service = UserAdminService()
        return admin_user_response("User retrieved successfully.", service, service.get_user(user_id))


class AdminUserTransitionController(APIView):
    permission_classes = [IsAdmin]
    serializer_class = AccountReasonSerializer
    success_message = None

    def post(self, request, user_id):
        reason = validated_body(self.serializer_class, request)["reason"]
        service = UserAdminService()
        user = self.perform_transition(service, user_id, request.user, reason)
        return admin_user_response(self.success_message, service, user)

    def perform_transition(self, service, user_id, admin, reason):
        raise NotImplementedError


class SuspendUserController(AdminUserTransitionController):
    success_message = "User suspended."

    def perform_transition(self, service, user_id, admin, reason):
        return service.suspend(user_id, admin, reason)


class DeactivateUserController(AdminUserTransitionController):
    success_message = "User deactivated."

    def perform_transition(self, service, user_id, admin, reason):
        return service.deactivate(user_id, admin, reason)


class ReactivateUserController(AdminUserTransitionController):
    serializer_class = ReactivateAccountSerializer
    success_message = "User reactivated."

    def perform_transition(self, service, user_id, admin, reason):
        return service.reactivate(user_id, admin, reason)
