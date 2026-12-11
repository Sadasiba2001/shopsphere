from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.common.responses import success_response
from src.common.throttling import client_throttle
from src.users_app.permissions import IsAdmin, IsCustomer, IsSeller
from src.users_app.serializers.account_deletion_serializer import (
    AccountDeletionListQuerySerializer,
    AccountDeletionSerializer,
    AdminDeletionEligibilitySerializer,
    DeleteOwnAccountSerializer,
    OwnDeletionEligibilitySerializer,
)
from src.users_app.serializers.user_admin_serializer import AccountReasonSerializer
from src.users_app.services.deletion.account_deletion_service import AccountDeletionService

ELIGIBILITY_MESSAGE = "Deletion eligibility retrieved successfully."


class OwnAccountDeletionController(APIView):
    permission_classes = [IsCustomer | IsSeller]
    throttle_classes = [client_throttle("account_deletion", methods=("POST",))]

    def get(self, request):
        eligibility = AccountDeletionService().check_own_account(request.user)
        return item_response(
            request,
            "eligibility",
            eligibility,
            OwnDeletionEligibilitySerializer,
            ELIGIBILITY_MESSAGE,
        )

    def post(self, request):
        data = validated_body(DeleteOwnAccountSerializer, request)
        AccountDeletionService().delete_own_account(request.user, data["password"], data["reason"])
        return success_response("Your account has been deleted.")


class AdminAccountDeletionController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, user_id):
        eligibility = AccountDeletionService().check_account(user_id)
        return item_response(
            request,
            "eligibility",
            eligibility,
            AdminDeletionEligibilitySerializer,
            ELIGIBILITY_MESSAGE,
        )

    def post(self, request, user_id):
        reason = validated_body(AccountReasonSerializer, request)["reason"]
        deletion = AccountDeletionService().delete_account(user_id, request.user, reason)
        return item_response(request, "deletion", deletion, AccountDeletionSerializer, "Account deleted.")


class AdminAccountDeletionListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(AccountDeletionListQuerySerializer, request)
        deletions = AccountDeletionService().list_deletions(filters)
        return paginated_response(
            request,
            self,
            deletions,
            AccountDeletionSerializer,
            "Account deletions retrieved successfully.",
        )
