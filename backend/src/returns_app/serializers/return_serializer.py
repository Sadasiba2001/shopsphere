from rest_framework import serializers

from src.cart_app.services.cart_pricing import money
from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.orders_app.serializers.order_serializer import MONEY_FIELD_OPTIONS, OrderItemSerializer
from src.returns_app.models import NOTE_LENGTH, ReturnReason, ReturnRequest, ReturnStatus, ReturnStatusHistory
from src.returns_app.repositories.return_repository import ORDERINGS
from src.returns_app.services.return_policy import (
    ADMIN_TRANSITIONS,
    CUSTOMER_TRANSITIONS,
    REFUND_ACTION,
    SELLER_TRANSITIONS,
    available_actions,
    can_send_refund,
)


class ReturnCreateSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    order_item_id = serializers.IntegerField(min_value=1)
    reason = serializers.ChoiceField(choices=ReturnReason.choices)
    details = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if attrs["reason"] == ReturnReason.OTHER and not attrs["details"]:
            raise serializers.ValidationError({"details": ["Tell us why you want to return this item."]})
        return attrs


class ReturnNoteSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    note = serializers.CharField(max_length=NOTE_LENGTH, required=False, allow_blank=True, default="")


class ReturnRejectSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    note = serializers.CharField(max_length=NOTE_LENGTH)


class ReturnCompleteSerializer(ReturnNoteSerializer):
    restock = serializers.BooleanField()


class ReturnListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ReturnStatus.choices, required=False)


class SellerReturnListQuerySerializer(ReturnListQuerySerializer):
    ordering = ordering_field(ORDERINGS)


class AdminReturnListQuerySerializer(SellerReturnListQuerySerializer):
    search = serializers.CharField(max_length=40, required=False, allow_blank=True)
    shop = serializers.IntegerField(min_value=1, required=False)


class ReturnHistorySerializer(serializers.ModelSerializer):
    changed_by_role = serializers.SerializerMethodField()

    class Meta:
        model = ReturnStatusHistory
        fields = ("id", "previous_status", "new_status", "note", "changed_by_role", "created_at")
        read_only_fields = fields

    def get_changed_by_role(self, entry):
        return entry.changed_by.role if entry.changed_by else None


class AdminReturnHistorySerializer(ReturnHistorySerializer):
    changed_by = serializers.SerializerMethodField()

    class Meta(ReturnHistorySerializer.Meta):
        fields = (*ReturnHistorySerializer.Meta.fields, "changed_by")
        read_only_fields = fields

    def get_changed_by(self, entry):
        user = entry.changed_by
        return None if user is None else {"id": user.id, "email": user.email, "role": user.role}


class ReturnSerializer(serializers.ModelSerializer):
    transitions = CUSTOMER_TRANSITIONS

    order = serializers.SerializerMethodField()
    item = OrderItemSerializer(source="order_item", read_only=True)
    refund_amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    refund = serializers.SerializerMethodField()
    actions = serializers.SerializerMethodField()
    history = ReturnHistorySerializer(many=True, read_only=True)

    class Meta:
        model = ReturnRequest
        fields = (
            "id",
            "reference",
            "status",
            "reason",
            "details",
            "refund_amount",
            "refund",
            "order",
            "item",
            "actions",
            "history",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_order(self, return_request):
        order = return_request.order_item.order
        return {"id": order.id, "order_number": order.order_number}

    def get_refund(self, return_request):
        if return_request.refund_status is None:
            return None
        return {"status": return_request.refund_status, "amount": str(money(return_request.refunded_amount))}

    def get_actions(self, return_request):
        return available_actions(return_request.status, self.transitions)


class SellerReturnSerializer(ReturnSerializer):
    transitions = SELLER_TRANSITIONS

    class Meta(ReturnSerializer.Meta):
        fields = (*ReturnSerializer.Meta.fields, "is_restocked")
        read_only_fields = fields


class AdminReturnSerializer(SellerReturnSerializer):
    transitions = ADMIN_TRANSITIONS

    customer = serializers.SerializerMethodField()
    history = AdminReturnHistorySerializer(many=True, read_only=True)

    class Meta(SellerReturnSerializer.Meta):
        fields = (*SellerReturnSerializer.Meta.fields, "customer")
        read_only_fields = fields

    def get_customer(self, return_request):
        customer = return_request.customer
        return {
            "id": customer.id,
            "email": customer.email,
            "first_name": customer.first_name,
            "last_name": customer.last_name,
        }

    def get_refund(self, return_request):
        refund = super().get_refund(return_request)
        return refund and {**refund, "payment_id": return_request.refund_payment_id}

    def get_actions(self, return_request):
        actions = super().get_actions(return_request)
        if can_send_refund(return_request.status, return_request.refund_status):
            actions.append(REFUND_ACTION)
        return actions


class ItemReturnStateSerializer(serializers.Serializer):
    order_item_id = serializers.IntegerField(read_only=True)
    can_return = serializers.SerializerMethodField()
    blocked_reason = serializers.CharField(read_only=True, allow_null=True)
    return_request = serializers.SerializerMethodField()

    def get_can_return(self, state):
        return state.blocked_reason is None

    def get_return_request(self, state):
        return_request = state.return_request
        if return_request is None:
            return None
        return {"id": return_request.id, "reference": return_request.reference, "status": return_request.status}
