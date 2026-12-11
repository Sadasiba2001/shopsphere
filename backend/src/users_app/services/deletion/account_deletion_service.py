import logging
from dataclasses import dataclass

from django.db import transaction

from src.orders_app.repositories.order_repository import OrderRepository
from src.shops_app.repositories.shop_repository import ShopRepository
from src.users_app.exceptions import (
    AccountAlreadyDeleted,
    AccountDeletionBlocked,
    AdminAccountNotDeletable,
    CannotDeleteOwnAccount,
    IncorrectPassword,
    UserNotFound,
)
from src.users_app.models import AccountDeletion, DeletionInitiator, User
from src.users_app.repositories.account_deletion_repository import AccountDeletionRepository
from src.users_app.repositories.user_repository import UserRepository
from src.users_app.services.account_status_policy import is_protected
from src.users_app.services.deletion.account_data_removal import AccountDataRemoval
from src.users_app.services.deletion.deletion_blockers import BlockerCode, DeletionBlocker, DeletionBlockerFinder

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeletionEligibility:
    user: User
    blockers: list
    deletion: AccountDeletion | None = None

    @property
    def can_delete(self):
        return not self.blockers


class AccountDeletionService:

    def __init__(
        self,
        user_repository=UserRepository,
        shop_repository=ShopRepository,
        order_repository=OrderRepository,
        deletion_repository=AccountDeletionRepository,
        blocker_finder=None,
        data_removal=None,
    ):
        self._user_repository = user_repository
        self._shop_repository = shop_repository
        self._order_repository = order_repository
        self._deletion_repository = deletion_repository
        self._blocker_finder = blocker_finder or DeletionBlockerFinder()
        self._data_removal = data_removal or AccountDataRemoval()

    def list_deletions(self, filters):
        return self._deletion_repository.list_all(filters)

    def check_own_account(self, user):
        return self._check(user, DeletionInitiator.SELF)

    def check_account(self, user_id):
        return self._check(self._require(self._user_repository.get_by_id(user_id)), DeletionInitiator.ADMIN)

    def delete_own_account(self, user, password, reason=""):
        if not user.check_password(password):
            raise IncorrectPassword()
        return self._delete(user.id, user, DeletionInitiator.SELF, reason)

    def delete_account(self, user_id, admin, reason):
        if user_id == admin.id:
            raise CannotDeleteOwnAccount()
        return self._delete(user_id, admin, DeletionInitiator.ADMIN, reason)

    def _check(self, user, initiated_by):
        if user.is_deleted:
            deletion = self._deletion_repository.get_for_user(user.id)
            return DeletionEligibility(user, [DeletionBlocker(BlockerCode.ALREADY_DELETED)], deletion)
        if is_protected(user):
            return DeletionEligibility(user, [DeletionBlocker(BlockerCode.ADMIN_ACCOUNT)])
        return DeletionEligibility(user, self._find_verified_blockers(user, initiated_by))

    def _find_verified_blockers(self, user, initiated_by):
        shop = self._shop_repository.get_by_owner(user.id)
        return self._blocker_finder.find_after_verification(user, shop, initiated_by)

    def _delete(self, user_id, actor, initiated_by, reason):
        user = self._require(self._user_repository.get_by_id(user_id))
        self._ensure_deletable(user)
        self._find_verified_blockers(user, initiated_by)
        with transaction.atomic():
            self._order_repository.lock_all_for_customer(user_id)
            user = self._require(self._user_repository.lock(user_id))
            self._ensure_deletable(user)
            shop = self._shop_repository.lock_for_owner(user.id)
            blockers = self._blocker_finder.find(user, shop, initiated_by)
            if blockers:
                raise AccountDeletionBlocked(blockers)
            self._data_removal.remove(user, shop)
            self._deletion_repository.record(user, initiated_by, actor, reason)
        logger.info("Account %s was deleted by user %s (%s)", user.id, actor.id, initiated_by)
        return self._deletion_repository.get_for_user(user.id)

    @staticmethod
    def _ensure_deletable(user):
        if user.is_deleted:
            raise AccountAlreadyDeleted()
        if is_protected(user):
            raise AdminAccountNotDeletable()

    @staticmethod
    def _require(user):
        if user is None:
            raise UserNotFound()
        return user
