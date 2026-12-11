from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body
from src.common.responses import success_response
from src.users_app.permissions import IsCustomer
from src.wishlist_app.serializers.wishlist_serializer import WishlistItemInputSerializer, WishlistItemSerializer
from src.wishlist_app.services.wishlist_service import WishlistService


class WishlistController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        items = WishlistService().list_items(request.user)
        return paginated_response(request, self, items, WishlistItemSerializer, "Wishlist retrieved successfully.")

    def post(self, request):
        data = validated_body(WishlistItemInputSerializer, request)
        item, created = WishlistService().add_product(request.user, data["product_id"])
        return item_response(
            request,
            "item",
            item,
            WishlistItemSerializer,
            "Added to your wishlist." if created else "Already in your wishlist.",
            status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class WishlistProductIdsController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        product_ids = WishlistService().list_product_ids(request.user)
        return success_response("Wishlist products retrieved successfully.", {"product_ids": product_ids})


class WishlistItemController(APIView):
    permission_classes = [IsCustomer]

    def delete(self, request, product_id):
        WishlistService().remove_product(request.user, product_id)
        return success_response("Removed from your wishlist.")
