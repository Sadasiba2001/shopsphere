from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.responses import success_response
from src.users_app.serializers.registration_serializer import RegistrationSerializer
from src.users_app.serializers.user_serializer import UserProfileSerializer
from src.users_app.services.registration.customer_registration import CustomerRegistration
from src.users_app.services.registration.seller_registration import SellerRegistration


class BaseRegistrationController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "registration"
    serializer_class = RegistrationSerializer
    registration_class = None
    success_message = None

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = self.registration_class().register(serializer.validated_data)
        return success_response(
            self.success_message,
            {"user": UserProfileSerializer(user).data},
            status.HTTP_201_CREATED,
        )


class CustomerRegistrationController(BaseRegistrationController):
    registration_class = CustomerRegistration
    success_message = "Customer registered successfully."


class SellerRegistrationController(BaseRegistrationController):
    registration_class = SellerRegistration
    success_message = "Seller registered successfully."
