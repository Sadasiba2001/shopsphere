from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response
from src.common.responses import success_response
from src.customers_app.serializers.address_serializer import (
    AddressCreateSerializer,
    AddressInputSerializer,
    AddressSerializer,
)
from src.customers_app.services.address_service import AddressService
from src.users_app.permissions import IsCustomer


def address_response(request, message, address, status_code=status.HTTP_200_OK):
    return item_response(request, "address", address, AddressSerializer, message, status_code)


class AddressCollectionController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        addresses = AddressService().list_my_addresses(request.user)
        return paginated_response(request, self, addresses, AddressSerializer, "Addresses retrieved successfully.")

    def post(self, request):
        serializer = AddressCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        address = AddressService().create_address(request.user, serializer.validated_data)
        return address_response(request, "Address added successfully.", address, status.HTTP_201_CREATED)


class AddressDetailController(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, address_id):
        address = AddressService().get_my_address(request.user, address_id)
        return address_response(request, "Address retrieved successfully.", address)

    def patch(self, request, address_id):
        service = AddressService()
        address = service.get_my_address(request.user, address_id)
        serializer = AddressInputSerializer(data=request.data, partial=True, context={"address": address})
        serializer.is_valid(raise_exception=True)
        address = service.update_my_address(request.user, address_id, serializer.validated_data)
        return address_response(request, "Address updated successfully.", address)

    def delete(self, request, address_id):
        AddressService().delete_my_address(request.user, address_id)
        return success_response("Address deleted successfully.")


class AddressSetDefaultController(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, address_id):
        address = AddressService().set_default_address(request.user, address_id)
        return address_response(request, "Default address updated.", address)
