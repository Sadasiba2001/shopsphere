from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.returns_app.serializers.return_serializer import (
    ReturnNoteSerializer,
    ReturnRejectSerializer,
    SellerReturnListQuerySerializer,
    SellerReturnSerializer,
)
from src.returns_app.services.return_policy import SELLER_ACCEPT, SELLER_REJECT
from src.returns_app.services.seller_return_service import SellerReturnService
from src.users_app.permissions import IsSeller


class SellerReturnListController(APIView):
    permission_classes = [IsSeller]

    def get(self, request):
        filters = validated_query(SellerReturnListQuerySerializer, request)
        returns = SellerReturnService().list_shop_returns(request.user, filters.get("status"), filters.get("ordering"))
        return paginated_response(request, self, returns, SellerReturnSerializer, "Returns retrieved successfully.")


class SellerReturnDetailController(APIView):
    permission_classes = [IsSeller]

    def get(self, request, return_id):
        return_request = SellerReturnService().get_shop_return(request.user, return_id)
        return item_response(
            request,
            "return_request",
            return_request,
            SellerReturnSerializer,
            "Return retrieved successfully.",
        )


class SellerReturnResponseController(APIView):
    permission_classes = [IsSeller]
    transition = None
    body_serializer = None
    success_message = None

    def post(self, request, return_id):
        data = validated_body(self.body_serializer, request)
        return_request = SellerReturnService().respond(request.user, return_id, self.transition, data["note"])
        return item_response(request, "return_request", return_request, SellerReturnSerializer, self.success_message)


class SellerReturnAcceptController(SellerReturnResponseController):
    transition = SELLER_ACCEPT
    body_serializer = ReturnNoteSerializer
    success_message = "Return accepted. An admin will make the final decision."


class SellerReturnRejectController(SellerReturnResponseController):
    transition = SELLER_REJECT
    body_serializer = ReturnRejectSerializer
    success_message = "Your objection was saved. An admin will make the final decision."
