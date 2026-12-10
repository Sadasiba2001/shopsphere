from django.db.models import Prefetch
from django.utils import timezone

from src.orders_app.models import Order, OrderItem, OrderStatus, OrderStatusHistory

REDACTION_BATCH_SIZE = 500


class OrderRepository:

    @staticmethod
    def create_order(**fields):
        return Order.objects.create(**fields)

    @staticmethod
    def create_items(order, items_fields):
        return OrderItem.objects.bulk_create([OrderItem(order=order, **fields) for fields in items_fields])

    @staticmethod
    def get_with_customer(order_id):
        return Order.objects.select_related("customer").get(pk=order_id)

    @staticmethod
    def list_items_with_shops(order_id, item_ids=None):
        items = OrderItem.objects.filter(order_id=order_id).select_related("shop__owner")
        if item_ids is not None:
            items = items.filter(pk__in=item_ids)
        return list(items)

    @staticmethod
    def has_received_product(customer_id, product_id):
        return OrderItem.objects.filter(
            order__customer_id=customer_id,
            product_id=product_id,
            status=OrderStatus.DELIVERED,
        ).exists()

    @staticmethod
    def find_item_for_customer(item_id, customer_id):
        return OrderItem.objects.filter(pk=item_id, order__customer_id=customer_id).first()

    @classmethod
    def get_for_customer(cls, order_id, customer_id):
        return cls._with_items(Order.objects.filter(pk=order_id, customer_id=customer_id)).first()

    @classmethod
    def list_for_customer(cls, customer_id, status=None):
        orders = Order.objects.filter(customer_id=customer_id)
        if status:
            orders = orders.filter(status=status)
        return cls._with_items(orders)

    @classmethod
    def get_for_shop(cls, order_id, shop_id):
        orders = Order.objects.filter(pk=order_id, items__shop_id=shop_id).distinct()
        return cls._with_items(orders, shop_id).first()

    @classmethod
    def list_for_shop(cls, shop_id, status=None):
        item_filter = {"items__shop_id": shop_id}
        if status:
            item_filter["items__status"] = status
        return cls._with_items(Order.objects.filter(**item_filter).distinct(), shop_id)

    @classmethod
    def get_by_id(cls, order_id):
        return cls._with_items(Order.objects.select_related("customer").filter(pk=order_id)).first()

    @classmethod
    def list_all(cls, filters):
        orders = Order.objects.select_related("customer")
        if filters.get("status"):
            orders = orders.filter(status=filters["status"])
        if filters.get("payment_status"):
            orders = orders.filter(payment_status=filters["payment_status"])
        if filters.get("search"):
            orders = orders.filter(order_number__icontains=filters["search"])
        if filters.get("customer") is not None:
            orders = orders.filter(customer_id=filters["customer"])
        if filters.get("shop") is not None:
            orders = orders.filter(items__shop_id=filters["shop"]).distinct()
        return cls._with_items(orders)

    @staticmethod
    def lock(order_id):
        return Order.objects.select_for_update().get(pk=order_id)

    @staticmethod
    def lock_all_for_customer(customer_id):
        orders = Order.objects.select_for_update().filter(customer_id=customer_id).order_by("pk")
        return list(orders.values_list("pk", flat=True))

    @staticmethod
    def order_ids_with_items(item_statuses, customer_id=None, shop_id=None):
        items = OrderItem.objects.filter(status__in=item_statuses)
        if customer_id is not None:
            items = items.filter(order__customer_id=customer_id)
        if shop_id is not None:
            items = items.filter(shop_id=shop_id)
        return items.order_by().values_list("order_id", flat=True).distinct()

    @staticmethod
    def redact_customer_details(customer_id, redacted_address):
        orders = list(Order.objects.filter(customer_id=customer_id))
        for order in orders:
            order.delivery_address = {**order.delivery_address, **redacted_address}
            order.customer_notes = ""
        Order.objects.bulk_update(orders, ["delivery_address", "customer_notes"], batch_size=REDACTION_BATCH_SIZE)

    @staticmethod
    def list_items(order_id, shop_id=None):
        items = OrderItem.objects.filter(order_id=order_id)
        if shop_id is not None:
            items = items.filter(shop_id=shop_id)
        return list(items.order_by("product_id"))

    @staticmethod
    def update_item_status_if(item_id, expected_statuses, target_status):
        updated_rows = OrderItem.objects.filter(pk=item_id, status__in=expected_statuses).update(
            status=target_status,
            updated_at=timezone.now(),
        )
        return updated_rows == 1

    @staticmethod
    def update_order(order, changes):
        for field_name, value in changes.items():
            setattr(order, field_name, value)
        order.save(update_fields=[*changes, "updated_at"])
        return order

    @staticmethod
    def _with_items(orders, shop_id=None):
        items = OrderItem.objects.all()
        history = OrderStatusHistory.objects.select_related("changed_by", "order_item")
        if shop_id is not None:
            items = items.filter(shop_id=shop_id)
            history = history.filter(order_item__shop_id=shop_id)
        return orders.prefetch_related(
            Prefetch("items", queryset=items, to_attr="visible_items"),
            Prefetch(
                "status_history",
                queryset=history,
                to_attr="history",
            ),
        )
