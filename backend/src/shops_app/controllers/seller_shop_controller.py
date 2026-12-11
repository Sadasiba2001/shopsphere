from rest_framework import status
from rest_framework.views import APIView

from src.common.responses import success_response
from src.shops_app.serializers.shop_serializer import ShopDetailsSerializer, ShopSerializer
from src.shops_app.services.shop_service import ShopService
from src.users_app.permissions import IsSeller


def shop_response(message, shop, status_code=status.HTTP_200_OK):
    return success_response(message, {"shop": ShopSerializer(shop).data}, status_code)


class ShopCreateController(APIView):
    permission_classes = [IsSeller]

    def post(self, request):
        serializer = ShopDetailsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        shop = ShopService().create_shop(request.user, serializer.validated_data)
        return shop_response("Shop created successfully.", shop, status.HTTP_201_CREATED)


class MyShopController(APIView):
    permission_classes = [IsSeller]

    def get(self, request):
        shop = ShopService().get_my_shop(request.user)
        return shop_response("Shop retrieved successfully.", shop)

    def patch(self, request):
        serializer = ShopDetailsSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        shop = ShopService().update_my_shop(request.user, serializer.validated_data)
        return shop_response("Shop updated successfully.", shop)


class MyShopSubmitController(APIView):
    permission_classes = [IsSeller]

    def post(self, request):
        shop = ShopService().submit_for_approval(request.user)
        return shop_response("Shop submitted for approval.", shop)


class MyShopResubmitController(APIView):
    permission_classes = [IsSeller]

    def post(self, request):
        shop = ShopService().resubmit_for_approval(request.user)
        return shop_response("Shop resubmitted for approval.", shop)
