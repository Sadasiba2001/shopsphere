from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.services.order_lookup import require_order


class AdminOrderService:

    def __init__(self, order_repository=OrderRepository):
        self._order_repository = order_repository

    def list_orders(self, filters):
        return self._order_repository.list_all(filters)

    def get_order(self, order_id):
        return require_order(self._order_repository.get_by_id(order_id))
