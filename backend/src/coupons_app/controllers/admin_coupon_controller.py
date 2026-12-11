from rest_framework import status
from rest_framework.views import APIView

from src.common.controller_responses import item_response, paginated_response, validated_body, validated_query
from src.coupons_app.serializers.coupon_serializer import (
    CouponCreateSerializer,
    CouponListQuerySerializer,
    CouponSerializer,
    CouponUpdateSerializer,
)
from src.coupons_app.services.coupon_admin_service import CouponAdminService
from src.users_app.permissions import IsAdmin


def coupon_response(request, coupon, message, status_code=status.HTTP_200_OK):
    return item_response(request, "coupon", coupon, CouponSerializer, message, status_code)


class AdminCouponCollectionController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        filters = validated_query(CouponListQuerySerializer, request)
        coupons = CouponAdminService().list_coupons(filters)
        return paginated_response(request, self, coupons, CouponSerializer, "Coupons retrieved successfully.")

    def post(self, request):
        coupon = CouponAdminService().create_coupon(request.user, validated_body(CouponCreateSerializer, request))
        return coupon_response(request, coupon, "Coupon created.", status.HTTP_201_CREATED)


class AdminCouponDetailController(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, coupon_id):
        return coupon_response(request, CouponAdminService().get_coupon(coupon_id), "Coupon retrieved successfully.")

    def patch(self, request, coupon_id):
        changes = validated_body(CouponUpdateSerializer, request)
        return coupon_response(request, CouponAdminService().update_coupon(coupon_id, changes), "Coupon updated.")


class AdminCouponActivationController(APIView):
    permission_classes = [IsAdmin]
    is_active = None
    success_message = None

    def post(self, request, coupon_id):
        coupon = CouponAdminService().set_active(coupon_id, self.is_active)
        return coupon_response(request, coupon, self.success_message)


class AdminCouponActivateController(AdminCouponActivationController):
    is_active = True
    success_message = "Coupon activated."


class AdminCouponDeactivateController(AdminCouponActivationController):
    is_active = False
    success_message = "Coupon deactivated."
