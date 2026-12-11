from django.db import IntegrityError, transaction
from django.utils import timezone

from src.common.slugs import generate_unique_slug
from src.shops_app.exceptions import (
    GstNumberInUse,
    InvalidShopTransition,
    OnlySellersCanOwnShops,
    ShopAlreadyExists,
    ShopFieldsLocked,
    ShopIncomplete,
    ShopLocked,
    ShopNotApproved,
    ShopNotFound,
)
from src.shops_app.models import ShopApprovalStatus
from src.shops_app.repositories.shop_repository import ShopRepository
from src.shops_app.services import shop_status_policy
from src.shops_app.services.shop_status_policy import RESUBMIT, SUBMIT
from src.users_app.models import User

SLUG_BASE_MAX_LENGTH = 150
DEFAULT_SLUG_BASE = "shop"


class ShopService:

    def __init__(self, shop_repository=ShopRepository):
        self._shop_repository = shop_repository

    def create_shop(self, owner, data):
        if owner.role != User.Role.SELLER:
            raise OnlySellersCanOwnShops()
        if self._shop_repository.exists_for_owner(owner.id):
            raise ShopAlreadyExists()
        self._ensure_gst_number_available(data.get("gst_number"))
        try:
            with transaction.atomic():
                return self._shop_repository.create(
                    owner=owner,
                    slug=self._generate_unique_slug(data["name"]),
                    **data,
                )
        except IntegrityError as error:
            if self._shop_repository.exists_for_owner(owner.id):
                raise ShopAlreadyExists() from error
            self._ensure_gst_number_available(data.get("gst_number"))
            raise

    def get_my_shop(self, owner):
        shop = self._shop_repository.get_by_owner(owner.id)
        if shop is None:
            raise ShopNotFound()
        return shop

    def update_my_shop(self, owner, changes):
        shop = self.get_my_shop(owner)
        if shop.approval_status not in shop_status_policy.EDITABLE_STATUSES:
            raise ShopLocked(shop.approval_status)
        if shop.approval_status == ShopApprovalStatus.APPROVED:
            self._ensure_unlocked_after_approval(shop, changes)
        self._ensure_gst_number_available(changes.get("gst_number"), shop.id)
        try:
            with transaction.atomic():
                return self._shop_repository.update_fields(shop, changes)
        except IntegrityError:
            self._ensure_gst_number_available(changes.get("gst_number"), shop.id)
            raise

    def submit_for_approval(self, owner):
        return self._move_to_pending(owner, SUBMIT)

    def resubmit_for_approval(self, owner):
        return self._move_to_pending(owner, RESUBMIT)

    def get_sellable_shop(self, owner):
        shop = self._shop_repository.get_by_owner(owner.id)
        if shop is None or not shop_status_policy.can_sell(shop):
            raise ShopNotApproved()
        return shop

    def get_sellable_shop_by_slug(self, slug):
        shop = self._shop_repository.get_by_slug(slug)
        if shop is None or not shop.owner.is_active or not shop_status_policy.can_sell(shop):
            raise ShopNotFound()
        return shop

    def _move_to_pending(self, owner, transition):
        shop = self.get_my_shop(owner)
        if not transition.is_allowed_from(shop.approval_status):
            raise InvalidShopTransition(transition.action, shop.approval_status)
        self._ensure_complete(shop)
        moved = self._shop_repository.update_status_if(
            shop.id,
            transition.source_statuses,
            transition.target_status,
            submitted_at=timezone.now(),
            rejection_reason="",
        )
        if not moved:
            raise InvalidShopTransition(transition.action, shop.approval_status)
        return self.get_my_shop(owner)

    def _ensure_gst_number_available(self, gst_number, exclude_shop_id=None):
        if gst_number and self._shop_repository.gst_number_in_use(gst_number, exclude_shop_id):
            raise GstNumberInUse()

    @staticmethod
    def _ensure_complete(shop):
        missing_fields = [
            field_name
            for field_name in shop_status_policy.REQUIRED_FOR_SUBMISSION
            if not str(getattr(shop, field_name)).strip()
        ]
        if missing_fields:
            raise ShopIncomplete(missing_fields)

    @staticmethod
    def _ensure_unlocked_after_approval(shop, changes):
        locked_fields = sorted(
            field_name
            for field_name in shop_status_policy.FIELDS_LOCKED_AFTER_APPROVAL
            if field_name in changes and changes[field_name] != getattr(shop, field_name)
        )
        if locked_fields:
            raise ShopFieldsLocked(locked_fields)

    def _generate_unique_slug(self, name):
        return generate_unique_slug(
            name,
            self._shop_repository.slug_exists,
            SLUG_BASE_MAX_LENGTH,
            DEFAULT_SLUG_BASE,
        )
