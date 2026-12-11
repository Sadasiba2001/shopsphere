from django.conf import settings
from django.db import models
from django.db.models import F, Q

from src.products_app.models import Product, ProductVariant
from src.products_app.option_choices import option_label
from src.shops_app.models import Shop

MONEY_OPTIONS = {"max_digits": 14, "decimal_places": 2}
STOCK_REFERENCE_PREFIX = "ORDER-ITEM-"
COUPON_CODE_LENGTH = 32


class OrderStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    CONFIRMED = "CONFIRMED", "Confirmed"
    PROCESSING = "PROCESSING", "Processing"
    SHIPPED = "SHIPPED", "Shipped"
    DELIVERED = "DELIVERED", "Delivered"
    CANCELLED = "CANCELLED", "Cancelled"


class OrderPaymentStatus(models.TextChoices):
    UNPAID = "UNPAID", "Unpaid"
    PAID = "PAID", "Paid"
    PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "Partially refunded"
    REFUNDED = "REFUNDED", "Refunded"


class Order(models.Model):

    Status = OrderStatus
    PaymentStatus = OrderPaymentStatus

    order_number = models.CharField(max_length=32, unique=True, editable=False)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=10, choices=OrderStatus.choices, default=OrderStatus.PENDING)
    payment_status = models.CharField(
        max_length=20,
        choices=OrderPaymentStatus.choices,
        default=OrderPaymentStatus.UNPAID,
    )
    subtotal = models.DecimalField(**MONEY_OPTIONS)
    discount_amount = models.DecimalField(default=0, **MONEY_OPTIONS)
    coupon_code = models.CharField(max_length=COUPON_CODE_LENGTH, blank=True)
    coupon_discount = models.DecimalField(default=0, **MONEY_OPTIONS)
    delivery_charge = models.DecimalField(default=0, **MONEY_OPTIONS)
    total_amount = models.DecimalField(**MONEY_OPTIONS)
    delivery_address = models.JSONField()
    customer_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=OrderStatus.values), name="order_status_valid"),
            models.CheckConstraint(
                condition=Q(payment_status__in=OrderPaymentStatus.values),
                name="order_payment_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(subtotal__gte=0)
                & Q(discount_amount__gte=0)
                & Q(delivery_charge__gte=0)
                & Q(total_amount__gte=0),
                name="order_amounts_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(coupon_discount=0) | (Q(coupon_discount__gt=0) & ~Q(coupon_code="")),
                name="order_coupon_discount_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["customer", "-created_at"], name="order_customer_created_idx"),
            models.Index(fields=["status", "-created_at"], name="order_status_created_idx"),
        ]

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):

    Status = OrderStatus

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT, related_name="order_items")
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT, related_name="order_items")
    shop_name = models.CharField(max_length=150)
    product_name = models.CharField(max_length=200)
    product_sku = models.CharField(max_length=64)
    product_image = models.CharField(max_length=255, blank=True)
    size = models.CharField(max_length=20, blank=True)
    color = models.CharField(max_length=30, blank=True)
    unit_price = models.DecimalField(**MONEY_OPTIONS)
    quantity = models.PositiveIntegerField()
    discount_amount = models.DecimalField(default=0, **MONEY_OPTIONS)
    item_total = models.DecimalField(**MONEY_OPTIONS)
    coupon_discount = models.DecimalField(default=0, **MONEY_OPTIONS)
    status = models.CharField(max_length=10, choices=OrderStatus.choices, default=OrderStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["shop_id", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=OrderStatus.values), name="order_item_status_valid"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="order_item_quantity_positive"),
            models.CheckConstraint(
                condition=Q(unit_price__gt=0) & Q(discount_amount__gte=0) & Q(item_total__gte=0),
                name="order_item_amounts_valid",
            ),
            models.CheckConstraint(
                condition=Q(coupon_discount__gte=0) & Q(coupon_discount__lte=F("item_total")),
                name="order_item_coupon_discount_valid",
            ),
            models.UniqueConstraint(fields=["order", "variant"], name="order_item_variant_unique_per_order"),
        ]
        indexes = [
            models.Index(fields=["shop", "status"], name="order_item_shop_status_idx"),
        ]

    def __str__(self):
        return f"{self.quantity} of product {self.product_id} in order {self.order_id}"

    @property
    def display_name(self):
        label = option_label(self.color, self.size)
        return f"{self.product_name} ({label})" if label else self.product_name

    @property
    def stock_reference(self):
        return f"{STOCK_REFERENCE_PREFIX}{self.pk}"


class OrderStatusHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_history")
    order_item = models.ForeignKey(
        OrderItem,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="status_history",
    )
    previous_status = models.CharField(max_length=10, choices=OrderStatus.choices, blank=True)
    new_status = models.CharField(max_length=10, choices=OrderStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_status_changes",
    )
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "order status history"
        constraints = [
            models.CheckConstraint(
                condition=Q(new_status__in=OrderStatus.values),
                name="order_history_new_status_valid",
            ),
        ]

    def __str__(self):
        return f"{self.previous_status or 'NEW'} -> {self.new_status} on order {self.order_id}"
