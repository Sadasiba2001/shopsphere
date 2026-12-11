from decimal import Decimal

from rest_framework import serializers

from src.common.ordering import ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.payments_app.models import GATEWAY_ID_LENGTH, REASON_LENGTH, Payment, PaymentStatus, PaymentTransaction, Refund
from src.payments_app.repositories.payment_repository import ORDERINGS
from src.payments_app.services.payment_policy import refundable_amount, to_paise

MONEY_FIELD_OPTIONS = {"max_digits": 14, "decimal_places": 2, "read_only": True}
GATEWAY_ID_FIELD_OPTIONS = {"max_length": GATEWAY_ID_LENGTH, "trim_whitespace": True}


class InitiatePaymentSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    order_id = serializers.IntegerField(min_value=1)


class VerifyPaymentSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    razorpay_order_id = serializers.CharField(**GATEWAY_ID_FIELD_OPTIONS)
    razorpay_payment_id = serializers.CharField(**GATEWAY_ID_FIELD_OPTIONS)
    razorpay_signature = serializers.CharField(max_length=128, trim_whitespace=True)


class PaymentFailureSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    razorpay_order_id = serializers.CharField(**GATEWAY_ID_FIELD_OPTIONS)
    razorpay_payment_id = serializers.CharField(**GATEWAY_ID_FIELD_OPTIONS)


class CreateRefundSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"), required=False)
    reason = serializers.CharField(max_length=REASON_LENGTH)


class PaymentListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=PaymentStatus.choices, required=False)


class CustomerPaymentListQuerySerializer(PaymentListQuerySerializer):
    order = serializers.IntegerField(min_value=1, required=False)


class AdminPaymentListQuerySerializer(PaymentListQuerySerializer):
    search = serializers.CharField(max_length=GATEWAY_ID_LENGTH, required=False, allow_blank=True)
    order_number = serializers.CharField(max_length=32, required=False, allow_blank=True)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    ordering = ordering_field(ORDERINGS)

    def validate(self, attrs):
        date_from, date_to = attrs.get("date_from"), attrs.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({"date_to": ["date_to must be on or after date_from."]})
        return attrs


class PaymentCheckoutSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(source="payment.id")
    payment_reference = serializers.CharField(source="payment.reference")
    order_id = serializers.IntegerField(source="payment.order_id")
    razorpay_order_id = serializers.CharField(source="payment.razorpay_order_id")
    razorpay_key_id = serializers.CharField(source="key_id")
    amount = serializers.SerializerMethodField()
    currency = serializers.CharField(source="payment.currency")
    status = serializers.CharField(source="payment.status")

    def get_amount(self, checkout):
        return to_paise(checkout.payment.amount)


class PaymentTransactionSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)

    class Meta:
        model = PaymentTransaction
        fields = ("id", "transaction_type", "status", "amount", "refund_id", "created_at")
        read_only_fields = fields


class AdminPaymentTransactionSerializer(PaymentTransactionSerializer):

    class Meta(PaymentTransactionSerializer.Meta):
        fields = (*PaymentTransactionSerializer.Meta.fields, "source", "gateway_reference", "metadata")
        read_only_fields = fields


class RefundSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)

    class Meta:
        model = Refund
        fields = ("id", "reference", "amount", "status", "reason", "razorpay_refund_id", "created_at", "updated_at")
        read_only_fields = fields


class AdminRefundSerializer(RefundSerializer):
    payment_id = serializers.IntegerField(read_only=True)
    requested_by = serializers.SerializerMethodField()

    class Meta(RefundSerializer.Meta):
        fields = (*RefundSerializer.Meta.fields, "payment_id", "trigger", "failure_reason", "requested_by")
        read_only_fields = fields

    def get_requested_by(self, refund):
        admin = refund.requested_by
        return None if admin is None else {"id": admin.id, "email": admin.email}


class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    refunds = RefundSerializer(many=True, read_only=True)
    transactions = PaymentTransactionSerializer(many=True, read_only=True)

    class Meta:
        model = Payment
        fields = (
            "id",
            "reference",
            "order_id",
            "order_number",
            "gateway",
            "razorpay_order_id",
            "razorpay_payment_id",
            "amount",
            "currency",
            "method",
            "status",
            "failure_reason",
            "paid_at",
            "refunds",
            "transactions",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class AdminPaymentSerializer(PaymentSerializer):
    customer = serializers.SerializerMethodField()
    refundable_amount = serializers.SerializerMethodField()
    refunds = AdminRefundSerializer(many=True, read_only=True)
    transactions = AdminPaymentTransactionSerializer(many=True, read_only=True)

    class Meta(PaymentSerializer.Meta):
        fields = (*PaymentSerializer.Meta.fields, "refundable_amount", "is_duplicate", "customer")
        read_only_fields = fields

    def get_refundable_amount(self, payment):
        return str(refundable_amount(payment))

    def get_customer(self, payment):
        customer = payment.customer
        return {"id": customer.id, "email": customer.email, "first_name": customer.first_name}
