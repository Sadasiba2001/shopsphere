from dataclasses import dataclass

from src.shops_app.models import ShopApprovalStatus


@dataclass(frozen=True)
class ShopTransition:
    action: str
    source_statuses: frozenset
    target_status: str

    def is_allowed_from(self, current_status):
        return current_status in self.source_statuses


SUBMIT = ShopTransition("submit", frozenset({ShopApprovalStatus.DRAFT}), ShopApprovalStatus.PENDING)
RESUBMIT = ShopTransition("resubmit", frozenset({ShopApprovalStatus.REJECTED}), ShopApprovalStatus.PENDING)
APPROVE = ShopTransition("approve", frozenset({ShopApprovalStatus.PENDING}), ShopApprovalStatus.APPROVED)
REJECT = ShopTransition("reject", frozenset({ShopApprovalStatus.PENDING}), ShopApprovalStatus.REJECTED)
SUSPEND = ShopTransition("suspend", frozenset({ShopApprovalStatus.APPROVED}), ShopApprovalStatus.SUSPENDED)
REACTIVATE = ShopTransition("reactivate", frozenset({ShopApprovalStatus.SUSPENDED}), ShopApprovalStatus.APPROVED)

SELLABLE_STATUSES = frozenset({ShopApprovalStatus.APPROVED})

EDITABLE_STATUSES = frozenset({
    ShopApprovalStatus.DRAFT,
    ShopApprovalStatus.REJECTED,
    ShopApprovalStatus.APPROVED,
})

FIELDS_LOCKED_AFTER_APPROVAL = frozenset({"name", "gst_number"})

REQUIRED_FOR_SUBMISSION = (
    "name",
    "description",
    "business_email",
    "business_phone",
    "address",
    "city",
    "state",
    "postal_code",
    "country",
)


def can_sell(shop):
    return shop.approval_status in SELLABLE_STATUSES
