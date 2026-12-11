from rest_framework.views import APIView

from src.common.pagination import StandardPagination
from src.common.responses import success_response
from src.shops_app.serializers.shop_serializer import (
    AdminActionReasonSerializer,
    AdminShopSerializer,
    ShopListQuerySerializer,
)
from src.shops_app.services.shop_approval_service import ShopApprovalService
from src.users_app.permissions import IsAdmin


def admin_shop_response(message, shop):
    return success_response(message, {"shop": AdminShopSerializer(shop).data})


class AdminShopListController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        query = ShopListQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        shops = ShopApprovalService().list_shops(
            query.validated_data.get("status"),
            query.validated_data.get("search"),
            query.validated_data.get("ordering"),
        )
        paginator = StandardPagination()
        page = paginator.paginate_queryset(shops, request, view=self)
        return paginator.paginated_success_response(
            "Shops retrieved successfully.",
            AdminShopSerializer(page, many=True).data,
        )


class AdminShopDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, shop_id):
        shop = ShopApprovalService().get_shop(shop_id)
        return admin_shop_response("Shop retrieved successfully.", shop)


class AdminShopTransitionController(APIView):
    permission_classes = [IsAdmin]
    success_message = None

    def post(self, request, shop_id):
        shop = self.perform_transition(ShopApprovalService(), shop_id, request)
        return admin_shop_response(self.success_message, shop)

    def perform_transition(self, service, shop_id, request):
        raise NotImplementedError

    @staticmethod
    def validated_reason(request):
        serializer = AdminActionReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data["reason"]


class ApproveShopController(AdminShopTransitionController):
    success_message = "Shop approved."

    def perform_transition(self, service, shop_id, request):
        return service.approve(shop_id, request.user)


class RejectShopController(AdminShopTransitionController):
    success_message = "Shop rejected."

    def perform_transition(self, service, shop_id, request):
        return service.reject(shop_id, request.user, self.validated_reason(request))


class SuspendShopController(AdminShopTransitionController):
    success_message = "Shop suspended."

    def perform_transition(self, service, shop_id, request):
        return service.suspend(shop_id, request.user, self.validated_reason(request))


class ReactivateShopController(AdminShopTransitionController):
    success_message = "Shop reactivated."

    def perform_transition(self, service, shop_id, request):
        return service.reactivate(shop_id, request.user)
