import secrets

from django.db import IntegrityError, transaction
from django.utils import timezone

from src.cart_app.services.cart_service import CartService
from src.cart_app.services.checkout_service import CheckoutService
from src.coupons_app.services.coupon_service import CouponService
from src.inventory_app.services.order_stock_service import OrderStockService
from src.orders_app.exceptions import OrderNumberUnavailable, OrderPartyUnavailable, OrderTotalChanged
from src.orders_app.models import OrderStatus
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.repositories.order_status_history_repository import OrderStatusHistoryRepository
from src.orders_app.services.order_notification_service import OrderNotificationService
from src.users_app.repositories.user_repository import UserRepository

ORDER_NUMBER_ATTEMPTS = 5
ADDRESS_SNAPSHOT_FIELDS = (
    "full_name",
    "phone",
    "address_line1",
    "address_line2",
    "city",
    "state",
    "postal_code",
    "country",
    "address_type",
)


def generate_order_number():
    return f"ORD-{timezone.now():%Y%m%d}-{secrets.token_hex(5).upper()}"


class OrderPlacementService:

    def __init__(
        self,
        order_repository=OrderRepository,
        history_repository=OrderStatusHistoryRepository,
        checkout_service=None,
        cart_service=None,
        stock_service=None,
        notifications=None,
        coupon_service=None,
        user_repository=UserRepository,
    ):
        self._order_repository = order_repository
        self._history_repository = history_repository
        self._checkout_service = checkout_service or CheckoutService()
        self._cart_service = cart_service or CartService()
        self._stock_service = stock_service or OrderStockService()
        self._notifications = notifications or OrderNotificationService()
        self._coupon_service = coupon_service or CouponService()
        self._user_repository = user_repository

    def place_order(self, customer, address_id, customer_notes="", expected_total=None, coupon_code=""):
        with transaction.atomic():
            checkout = self._checkout_service.preview(customer, address_id, coupon_code, for_order=True)
            if expected_total is not None and expected_total != checkout.total:
                raise OrderTotalChanged()
            self._lock_parties(customer, checkout.summary.lines)
            order = self._create_order(customer, checkout, customer_notes)
            items_fields = [
                {**self._item_fields(line), "coupon_discount": checkout.coupon_discount_for(line)}
                for line in checkout.summary.lines
            ]
            items = self._order_repository.create_items(order, items_fields)
            if checkout.coupon:
                self._coupon_service.redeem(checkout.coupon, order)
            self._history_repository.record(order, OrderStatus.PENDING, customer)
            for item in sorted(items, key=lambda order_item: order_item.variant_id):
                self._stock_service.deduct_for_order(item.stock_reference, {item.variant_id: item.quantity}, customer)
            self._cart_service.clear(customer)
            self._notifications.order_placed(order.id)
        return self._order_repository.get_for_customer(order.id, customer.id)

    def _lock_parties(self, customer, lines):
        user_ids = {customer.id, *(line.product.shop.owner_id for line in lines)}
        if self._user_repository.lock_active(user_ids) != user_ids:
            raise OrderPartyUnavailable()

    def _create_order(self, customer, checkout, customer_notes):
        summary = checkout.summary
        fields = {
            "customer": customer,
            "status": OrderStatus.PENDING,
            "subtotal": summary.subtotal,
            "discount_amount": summary.discount_total,
            "coupon_code": checkout.coupon_code,
            "coupon_discount": checkout.coupon_discount,
            "delivery_charge": summary.delivery_charge,
            "total_amount": checkout.total,
            "delivery_address": {field: getattr(checkout.address, field) for field in ADDRESS_SNAPSHOT_FIELDS},
            "customer_notes": customer_notes,
        }
        for _ in range(ORDER_NUMBER_ATTEMPTS):
            try:
                with transaction.atomic():
                    return self._order_repository.create_order(order_number=generate_order_number(), **fields)
            except IntegrityError:
                continue
        raise OrderNumberUnavailable()

    @staticmethod
    def _item_fields(line):
        product = line.product
        variant = line.variant
        image = product.image_for(variant.color)
        return {
            "product": product,
            "variant": variant,
            "size": variant.size,
            "color": variant.color,
            "shop": product.shop,
            "shop_name": product.shop.name,
            "product_name": product.name,
            "product_sku": product.sku,
            "product_image": image.image if image else "",
            "unit_price": line.original_unit_price,
            "quantity": line.quantity,
            "discount_amount": line.discount,
            "item_total": line.item_total,
            "status": OrderStatus.PENDING,
        }
