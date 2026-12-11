from django.db import transaction
from django.utils import timezone

from src.notifications_app.services.email_notifications import EmailNotifications
from src.shops_app.exceptions import InvalidShopTransition, ShopNotFound
from src.shops_app.repositories.shop_repository import ShopRepository
from src.shops_app.services.shop_status_policy import APPROVE, REACTIVATE, REJECT, SUSPEND


class ShopApprovalService:

    def __init__(self, shop_repository=ShopRepository, notifications=None):
        self._shop_repository = shop_repository
        self._notifications = notifications or EmailNotifications()

    def list_shops(self, approval_status=None, search=None, ordering=None):
        return self._shop_repository.list(approval_status, search, ordering)

    def get_shop(self, shop_id):
        shop = self._shop_repository.get_by_id(shop_id)
        if shop is None:
            raise ShopNotFound()
        return shop

    def approve(self, shop_id, admin):
        shop = self._apply(shop_id, APPROVE, admin, rejection_reason="")
        self._notify_after_commit(self._notifications.send_shop_approved, shop)
        return shop

    def reject(self, shop_id, admin, reason):
        shop = self._apply(shop_id, REJECT, admin, rejection_reason=reason)
        self._notify_after_commit(self._notifications.send_shop_rejected, shop)
        return shop

    def suspend(self, shop_id, admin, reason):
        shop = self._apply(shop_id, SUSPEND, admin, suspension_reason=reason, suspended_at=timezone.now())
        self._notify_after_commit(self._notifications.send_shop_suspended, shop)
        return shop

    def reactivate(self, shop_id, admin):
        shop = self._apply(shop_id, REACTIVATE, admin, suspension_reason="", suspended_at=None)
        self._notify_after_commit(self._notifications.send_shop_reactivated, shop)
        return shop

    def _apply(self, shop_id, transition, admin, **changes):
        shop = self.get_shop(shop_id)
        if not transition.is_allowed_from(shop.approval_status):
            raise InvalidShopTransition(transition.action, shop.approval_status)
        moved = self._shop_repository.update_status_if(
            shop.id,
            transition.source_statuses,
            transition.target_status,
            reviewed_by=admin,
            reviewed_at=timezone.now(),
            **changes,
        )
        if not moved:
            raise InvalidShopTransition(transition.action, shop.approval_status)
        return self.get_shop(shop_id)

    @staticmethod
    def _notify_after_commit(send, shop):
        transaction.on_commit(lambda: send(shop), robust=True)
