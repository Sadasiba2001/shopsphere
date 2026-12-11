from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.services.order_lookup import require_order
from src.orders_app.services.order_status_policy import CANCEL
from src.orders_app.services.order_status_service import OrderStatusService


class CustomerOrderService:

    def __init__(self, order_repository=OrderRepository, status_service=None):
        self._order_repository = order_repository
        self._status_service = status_service or OrderStatusService()

    def list_my_orders(self, customer, status=None):
        return self._order_repository.list_for_customer(customer.id, status)

    def get_my_order(self, customer, order_id):
        return require_order(self._order_repository.get_for_customer(order_id, customer.id))

    def cancel_my_order(self, customer, order_id, reason="", item_ids=None):
        order = self.get_my_order(customer, order_id)
        self._status_service.apply(order.id, CANCEL, customer, reason, item_ids=item_ids)
        return self.get_my_order(customer, order.id)
