from rest_framework import serializers

from src.cart_app.services.cart_pricing import ZERO, money
from src.common.ordering import DATE_ORDERINGS, ordering_field
from src.common.serializers import RejectUnknownFieldsMixin
from src.common.storage.media_files import resolve_image_url
from src.coupons_app.serializers.coupon_serializer import CouponCodeField
from src.orders_app.models import Order, OrderItem, OrderPaymentStatus, OrderStatus, OrderStatusHistory
from src.orders_app.repositories.order_repository import ADMIN_ORDERINGS
from src.orders_app.services.order_status_policy import CANCELLABLE_ITEM_STATUSES, derive_order_status, is_payable

MONEY_FIELD_OPTIONS = {"max_digits": 14, "decimal_places": 2, "read_only": True}


class PlaceOrderSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    address_id = serializers.IntegerField(min_value=1)
    customer_notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    expected_total = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    coupon_code = CouponCodeField(required=False, allow_blank=True, default="")


class CancelOrderSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class SellerCancelItemsSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=255)
    item_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1,
        max_length=100,
        required=False,
    )


class OrderListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=OrderStatus.choices, required=False)


class SellerOrderListQuerySerializer(OrderListQuerySerializer):
    ordering = ordering_field(DATE_ORDERINGS)


class AdminOrderListQuerySerializer(OrderListQuerySerializer):
    search = serializers.CharField(max_length=32, required=False, allow_blank=True)
    customer = serializers.IntegerField(min_value=1, required=False)
    shop = serializers.IntegerField(min_value=1, required=False)
    payment_status = serializers.ChoiceField(choices=OrderPaymentStatus.choices, required=False)
    ordering = ordering_field(ADMIN_ORDERINGS)


class OrderItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(read_only=True)
    shop = serializers.SerializerMethodField()
    product_image = serializers.SerializerMethodField()
    unit_price = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    discount_amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    item_total = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    coupon_discount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product_id",
            "shop",
            "product_name",
            "product_sku",
            "size",
            "color",
            "product_image",
            "unit_price",
            "quantity",
            "discount_amount",
            "item_total",
            "coupon_discount",
            "status",
            "can_cancel",
        )
        read_only_fields = fields

    def get_shop(self, item):
        return {"id": item.shop_id, "name": item.shop_name}

    def get_can_cancel(self, item):
        return item.status in CANCELLABLE_ITEM_STATUSES

    def get_product_image(self, item):
        return resolve_image_url(item.product_image, self.context.get("request"))


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    order_item_id = serializers.IntegerField(read_only=True, allow_null=True)
    product_name = serializers.SerializerMethodField()
    changed_by_role = serializers.SerializerMethodField()

    class Meta:
        model = OrderStatusHistory
        fields = (
            "id",
            "order_item_id",
            "product_name",
            "previous_status",
            "new_status",
            "reason",
            "changed_by_role",
            "created_at",
        )
        read_only_fields = fields

    def get_product_name(self, entry):
        return entry.order_item.display_name if entry.order_item else None

    def get_changed_by_role(self, entry):
        return entry.changed_by.role if entry.changed_by else None


class AdminOrderStatusHistorySerializer(OrderStatusHistorySerializer):
    changed_by = serializers.SerializerMethodField()

    class Meta(OrderStatusHistorySerializer.Meta):
        fields = (*OrderStatusHistorySerializer.Meta.fields, "changed_by")
        read_only_fields = fields

    def get_changed_by(self, entry):
        user = entry.changed_by
        if user is None:
            return None
        return {"id": user.id, "email": user.email, "role": user.role}


class OrderSerializer(serializers.ModelSerializer):
    shops = serializers.SerializerMethodField()
    item_count = serializers.SerializerMethodField()
    is_payable = serializers.SerializerMethodField()
    subtotal = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    discount_amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    coupon_discount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    delivery_charge = serializers.DecimalField(**MONEY_FIELD_OPTIONS)
    total_amount = serializers.DecimalField(**MONEY_FIELD_OPTIONS)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "status",
            "payment_status",
            "is_payable",
            "item_count",
            "subtotal",
            "discount_amount",
            "coupon_code",
            "coupon_discount",
            "delivery_charge",
            "total_amount",
            "delivery_address",
            "customer_notes",
            "shops",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_is_payable(self, order):
        return is_payable(order)

    def get_item_count(self, order):
        return sum(item.quantity for item in order.visible_items if item.status != OrderStatus.CANCELLED)

    def get_shops(self, order):
        groups = {}
        for item in order.visible_items:
            group = groups.setdefault(item.shop_id, {"id": item.shop_id, "name": item.shop_name, "items": []})
            group["items"].append(OrderItemSerializer(item, context=self.context).data)
        return list(groups.values())


class OrderTrackingSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(source="visible_items", many=True, read_only=True)
    history = OrderStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ("id", "order_number", "status", "items", "history", "created_at", "updated_at")
        read_only_fields = fields


class SellerOrderSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    items = OrderItemSerializer(source="visible_items", many=True, read_only=True)
    items_total = serializers.SerializerMethodField()
    item_history = OrderStatusHistorySerializer(source="history", many=True, read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "status",
            "payment_status",
            "items",
            "items_total",
            "delivery_address",
            "customer_notes",
            "item_history",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_status(self, order):
        return derive_order_status([item.status for item in order.visible_items])

    def get_items_total(self, order):
        active_totals = (item.item_total for item in order.visible_items if item.status != OrderStatus.CANCELLED)
        return str(money(sum(active_totals, ZERO)))


class AdminOrderSerializer(OrderSerializer):
    customer = serializers.SerializerMethodField()
    history = AdminOrderStatusHistorySerializer(many=True, read_only=True)

    class Meta(OrderSerializer.Meta):
        fields = (*OrderSerializer.Meta.fields, "customer", "history")
        read_only_fields = fields

    def get_customer(self, order):
        customer = order.customer
        return {
            "id": customer.id,
            "email": customer.email,
            "first_name": customer.first_name,
            "last_name": customer.last_name,
        }
