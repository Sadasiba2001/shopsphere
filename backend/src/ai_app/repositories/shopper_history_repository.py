from src.cart_app.models import CartItem
from src.orders_app.models import OrderItem, OrderStatus

RECENT_PURCHASE_LIMIT = 50
PRODUCT_FIELDS = ("product_id", "product__category_id", "product__category__parent_id", "product__category__name")


class ShopperHistoryRepository:

    @staticmethod
    def purchased_products(customer_id):
        return list(
            OrderItem.objects.filter(order__customer_id=customer_id)
            .exclude(status=OrderStatus.CANCELLED)
            .order_by("-created_at")
            .values(*PRODUCT_FIELDS)[:RECENT_PURCHASE_LIMIT]
        )

    @staticmethod
    def cart_products(customer_id):
        return list(CartItem.objects.filter(cart__customer_id=customer_id).values(*PRODUCT_FIELDS))
