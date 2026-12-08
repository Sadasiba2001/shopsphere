from django.utils import timezone

from src.shops_app.exceptions import InvalidShopTransition, ShopNotFound
from src.shops_app.repositories.shop_repository import ShopRepository
from src.shops_app.services.shop_status_policy import APPROVE, REACTIVATE, REJECT, SUSPEND


class ShopApprovalService:

    def __init__(self, shop_repository=ShopRepository):
        self._shop_repository = shop_repository

    def list_shops(self, approval_status=None):
        return self._shop_repository.list(approval_status)

    def get_shop(self, shop_id):
        shop = self._shop_repository.get_by_id(shop_id)
        if shop is None:
            raise ShopNotFound()
        return shop

    def approve(self, shop_id, admin):
        return self._apply(shop_id, APPROVE, admin, rejection_reason="")

    def reject(self, shop_id, admin, reason):
        return self._apply(shop_id, REJECT, admin, rejection_reason=reason)

    def suspend(self, shop_id, admin, reason):
        return self._apply(shop_id, SUSPEND, admin, suspension_reason=reason, suspended_at=timezone.now())

    def reactivate(self, shop_id, admin):
        return self._apply(shop_id, REACTIVATE, admin, suspension_reason="", suspended_at=None)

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
