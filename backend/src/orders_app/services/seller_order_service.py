from src.orders_app.exceptions import ShopCannotFulfilOrders
from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.services.order_lookup import require_order
from src.orders_app.services.order_status_policy import CANCEL, SELLER_TRANSITIONS
from src.orders_app.services.order_status_service import OrderStatusService
from src.shops_app.services.shop_service import ShopService
from src.shops_app.services.shop_status_policy import can_sell


class SellerOrderService:

    def __init__(self, order_repository=OrderRepository, status_service=None, shop_service=None):
        self._order_repository = order_repository
        self._status_service = status_service or OrderStatusService()
        self._shop_service = shop_service or ShopService()

    def list_my_orders(self, owner, status=None, ordering=None):
        shop = self._shop_service.get_my_shop(owner)
        return self._order_repository.list_for_shop(shop.id, status, ordering)

    def get_my_order(self, owner, order_id):
        shop = self._shop_service.get_my_shop(owner)
        return self._get_for_shop(order_id, shop)

    def update_my_items(self, owner, order_id, action):
        return self._apply(owner, order_id, SELLER_TRANSITIONS[action])

    def cancel_my_items(self, owner, order_id, reason, item_ids=None):
        return self._apply(owner, order_id, CANCEL, reason, item_ids)

    def _apply(self, owner, order_id, transition, reason="", item_ids=None):
        shop = self._shop_service.get_my_shop(owner)
        order = self._get_for_shop(order_id, shop)
        if not can_sell(shop):
            raise ShopCannotFulfilOrders()
        self._status_service.apply(order.id, transition, owner, reason, shop_id=shop.id, item_ids=item_ids)
        return self._get_for_shop(order.id, shop)

    def _get_for_shop(self, order_id, shop):
        return require_order(self._order_repository.get_for_shop(order_id, shop.id))
