from src.orders_app.models import OrderStatusHistory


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
