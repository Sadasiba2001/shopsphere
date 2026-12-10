from django.db import transaction

from src.notifications_app.services.order_emails import OrderEmails
from src.orders_app.models import OrderStatus
from src.orders_app.repositories.order_repository import OrderRepository


class OrderNotificationService:

    def __init__(self, order_repository=OrderRepository, emails=None):
        self._order_repository = order_repository
        self._emails = emails or OrderEmails()

    def order_placed(self, order_id):
        self._after_commit(lambda: self._send_order_placed(order_id))

    def items_changed(self, order_id, item_ids, target_status, changed_by, reason=""):
        send = self._send_cancellation if target_status == OrderStatus.CANCELLED else self._send_update
        self._after_commit(lambda: send(order_id, item_ids, target_status, changed_by, reason))

    def _send_order_placed(self, order_id):
        order = self._order_repository.get_with_customer(order_id)
        items = self._order_repository.list_items_with_shops(order_id)
        self._after_commit(lambda: self._emails.send_order_placed(order, items))
        for shop, shop_items in self._by_shop(items):
            self._after_commit(lambda shop=shop, rows=shop_items: self._emails.send_new_order(shop, order, rows))

    def _send_update(self, order_id, item_ids, target_status, changed_by, reason):
        order = self._order_repository.get_with_customer(order_id)
        items = self._order_repository.list_items_with_shops(order_id, item_ids)
        for shop, shop_items in self._by_shop(items):
            self._emails.send_items_updated(shop, order, shop_items, OrderStatus(target_status).label)

    def _send_cancellation(self, order_id, item_ids, target_status, changed_by, reason):
        order = self._order_repository.get_with_customer(order_id)
        items = self._order_repository.list_items_with_shops(order_id, item_ids)
        self._after_commit(lambda: self._emails.send_cancellation_to_customer(order, items, reason))
        for shop, shop_items in self._by_shop(items):
            if shop.owner_id != changed_by.id:
                self._after_commit(
                    lambda shop=shop, rows=shop_items: self._emails.send_cancellation_to_seller(shop, order, rows, reason)
                )

    @staticmethod
    def _by_shop(items):
        groups = {}
        for item in items:
            groups.setdefault(item.shop_id, (item.shop, []))[1].append(item)
        return groups.values()

    @staticmethod
    def _after_commit(send):
        transaction.on_commit(send, robust=True)
