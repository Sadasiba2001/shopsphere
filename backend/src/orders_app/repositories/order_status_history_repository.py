from src.orders_app.models import OrderStatus, OrderStatusHistory


class OrderStatusHistoryRepository:

    @staticmethod
    def record(order, new_status, changed_by, previous_status="", order_item=None, reason=""):
        return OrderStatusHistory.objects.create(
            order=order,
            order_item=order_item,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            reason=reason,
        )

    @staticmethod
    def delivered_dates(order_id):
        deliveries = OrderStatusHistory.objects.filter(
            order_id=order_id,
            order_item__isnull=False,
            new_status=OrderStatus.DELIVERED,
        )
        return dict(deliveries.values_list("order_item_id", "created_at"))
