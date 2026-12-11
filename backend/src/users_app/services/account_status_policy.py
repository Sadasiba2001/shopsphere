from dataclasses import dataclass

from src.users_app.models import AccountAction, AccountStatus, User


@dataclass(frozen=True)
class AccountTransition:
    action: str
    source_statuses: frozenset

    def is_allowed_from(self, current_status):
        return current_status in self.source_statuses


SUSPEND = AccountTransition(AccountAction.SUSPEND, frozenset({AccountStatus.ACTIVE}))
DEACTIVATE = AccountTransition(AccountAction.DEACTIVATE, frozenset({AccountStatus.ACTIVE, AccountStatus.SUSPENDED}))
REACTIVATE = AccountTransition(
    AccountAction.REACTIVATE,
    frozenset({AccountStatus.SUSPENDED, AccountStatus.DEACTIVATED}),
)


def is_protected(user):
    return user.role == User.Role.ADMIN or user.is_staff or user.is_superuser
