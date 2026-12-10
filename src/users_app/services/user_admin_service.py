from django.db import transaction
from django.utils import timezone

from src.users_app.exceptions import (
    CannotManageOwnAccount,
    InvalidAccountTransition,
    ProtectedAdminAccount,
    UserNotFound,
)
from src.users_app.repositories.user_admin_action_repository import UserAdminActionRepository
from src.users_app.repositories.user_repository import UserRepository
from src.users_app.services.account_status_policy import DEACTIVATE, REACTIVATE, SUSPEND, is_protected


class UserAdminService:

    def __init__(self, user_repository=UserRepository, action_repository=UserAdminActionRepository):
        self._user_repository = user_repository
        self._action_repository = action_repository

    def list_users(self, filters):
        return self._user_repository.list_all(filters)

    def get_user(self, user_id):
        return self._require(self._user_repository.get_with_shop(user_id))

    def list_actions(self, user_id):
        return self._action_repository.list_for_user(user_id)

    def suspend(self, user_id, admin, reason):
        return self._apply(user_id, SUSPEND, admin, reason, is_active=False, suspended_at=timezone.now())

    def deactivate(self, user_id, admin, reason):
        return self._apply(user_id, DEACTIVATE, admin, reason, is_active=False, suspended_at=None)

    def reactivate(self, user_id, admin, reason=""):
        return self._apply(user_id, REACTIVATE, admin, reason, is_active=True, suspended_at=None, status_reason="")

    def _apply(self, user_id, transition, admin, reason, **changes):
        with transaction.atomic():
            user = self._require(self._user_repository.lock(user_id))
            if user.id == admin.id:
                raise CannotManageOwnAccount()
            if is_protected(user):
                raise ProtectedAdminAccount()
            if not transition.is_allowed_from(user.account_status):
                raise InvalidAccountTransition(transition.action, user.account_status)
            self._user_repository.update_fields(user, {"status_reason": reason, **changes})
            self._action_repository.record(user, transition.action, reason, admin)
        return self.get_user(user_id)

    @staticmethod
    def _require(user):
        if user is None:
            raise UserNotFound()
        return user
