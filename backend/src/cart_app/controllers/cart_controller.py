from rest_framework.views import APIView

from src.cart_app.serializers.cart_serializer import (
    CartItemAddSerializer,
    CartItemUpdateSerializer,
    CartSerializer,
)
from src.cart_app.services.cart_service import CartService
from src.common.controller_responses import item_response
from src.users_app.permissions import IsCustomer


def cart_response(request, message, summary):
    return item_response(request, "cart", summary, CartSerializer, message)


class CartController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        return cart_response(request, "Cart retrieved successfully.", CartService().get_my_cart(request.user))


class CartItemCollectionController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = CartItemAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        summary = CartService().add_item(request.user, **serializer.validated_data)
        return cart_response(request, "Item added to cart.", summary)


class CartItemDetailController(APIView):
    permission_classes = [IsCustomer]

    def patch(self, request, item_id):
        serializer = CartItemUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        summary = CartService().update_item(request.user, item_id, serializer.validated_data["quantity"])
        return cart_response(request, "Cart item updated.", summary)

    def delete(self, request, item_id):
        summary = CartService().remove_item(request.user, item_id)
        return cart_response(request, "Item removed from cart.", summary)


class CartClearController(APIView):
    permission_classes = [IsCustomer]

    def delete(self, request):
        return cart_response(request, "Cart cleared.", CartService().clear(request.user))
