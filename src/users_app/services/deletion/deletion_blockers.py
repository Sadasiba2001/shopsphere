from dataclasses import dataclass

from django.db import models

from src.orders_app.repositories.order_repository import OrderRepository
from src.orders_app.services.order_status_policy import ACTIVE_ORDER_STATUSES
from src.payments_app.services.payment_obligation_service import PaymentObligationService
from src.returns_app.services.return_obligation_service import ReturnObligationService
from src.shops_app.models import ShopApprovalStatus
from src.users_app.models import DeletionInitiator
from src.users_app.services.deletion.payment_verification import PaymentVerification


class BlockerCode(models.TextChoices):
    ALREADY_DELETED = "ALREADY_DELETED", "This account has already been deleted."
    ADMIN_ACCOUNT = "ADMIN_ACCOUNT", "Administrator accounts cannot be deleted here."
    ACTIVE_ORDERS = "ACTIVE_ORDERS", "Some orders are still in progress. They must be delivered or cancelled first."
    PENDING_PAYMENTS = "PENDING_PAYMENTS", "Some payments are still being processed."
    PENDING_REFUNDS = "PENDING_REFUNDS", "Some refunds have not been completed."
    OPEN_RETURNS = "OPEN_RETURNS", "Some returns have not been resolved."
    SHOP_SUSPENDED = "SHOP_SUSPENDED", "The shop is suspended. Contact support to delete this account."


GATEWAY_VERIFIABLE_CODES = frozenset({
    BlockerCode.PENDING_PAYMENTS,
    BlockerCode.PENDING_REFUNDS,
    BlockerCode.OPEN_RETURNS,
})


@dataclass(frozen=True)
class DeletionBlocker:
    code: str
    count: int = 1

    @property
    def message(self):
        return BlockerCode(self.code).label


class DeletionBlockerFinder:

    def __init__(
        self,
        order_repository=OrderRepository,
        payment_obligations=None,
        return_obligations=None,
        payment_verification=None,
    ):
        self._order_repository = order_repository
        self._payment_obligations = payment_obligations or PaymentObligationService()
        self._return_obligations = return_obligations or ReturnObligationService()
        self._payment_verification = payment_verification or PaymentVerification(
            self._payment_obligations,
            self._return_obligations,
        )

    def find_after_verification(self, user, shop, initiated_by):
        blockers = self.find(user, shop, initiated_by)
        if not blockers or any(blocker.code not in GATEWAY_VERIFIABLE_CODES for blocker in blockers):
            return blockers
        self._payment_verification.verify(self._owners(user, shop))
        return self.find(user, shop, initiated_by)

    def find(self, user, shop, initiated_by):
        counters = (
            (BlockerCode.ACTIVE_ORDERS, self._count_active_orders),
            (BlockerCode.PENDING_PAYMENTS, self._payment_obligations.count_unsettled_payments),
            (BlockerCode.PENDING_REFUNDS, self._payment_obligations.count_outstanding_refunds),
            (BlockerCode.OPEN_RETURNS, self._return_obligations.count_unresolved),
        )
        owners = self._owners(user, shop)
        totals = ((code, sum(count(**owner) for owner in owners)) for code, count in counters)
        blockers = [DeletionBlocker(code, total) for code, total in totals if total]
        if self._is_suspended_shop(shop) and initiated_by == DeletionInitiator.SELF:
            blockers.append(DeletionBlocker(BlockerCode.SHOP_SUSPENDED))
        return blockers

    def _count_active_orders(self, **owner):
        return self._order_repository.order_ids_with_items(ACTIVE_ORDER_STATUSES, **owner).count()

    @staticmethod
    def _owners(user, shop):
        owners = [{"customer_id": user.id}]
        if shop is not None:
            owners.append({"shop_id": shop.id})
        return owners

    @staticmethod
    def _is_suspended_shop(shop):
        return shop is not None and shop.approval_status == ShopApprovalStatus.SUSPENDED
