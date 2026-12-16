from django.utils import timezone

from src.common.catalog_cache import catalog_cache
from src.common.ordering import DATE_ORDERINGS, apply_ordering
from src.shops_app.models import Shop, ShopApprovalStatus

ORDERINGS = {
    **DATE_ORDERINGS,
    "name": ("name", "id"),
    "-name": ("-name", "-id"),
}


class ShopRepository:

    @staticmethod
    def create(owner, slug, **fields):
        return Shop.objects.create(owner=owner, slug=slug, **fields)

    @staticmethod
    def exists_for_owner(owner_id):
        return Shop.objects.filter(owner_id=owner_id).exists()

    @staticmethod
    def slug_exists(slug):
        return Shop.objects.filter(slug=slug).exists()

    @staticmethod
    def gst_number_in_use(gst_number, exclude_shop_id=None):
        open_shops = Shop.objects.exclude(approval_status=ShopApprovalStatus.CLOSED)
        return open_shops.filter(gst_number=gst_number).exclude(pk=exclude_shop_id).exists()

    @staticmethod
    def get_by_owner(owner_id):
        return Shop.objects.filter(owner_id=owner_id).first()

    @staticmethod
    def lock_for_owner(owner_id):
        return Shop.objects.select_for_update().filter(owner_id=owner_id).first()

    @staticmethod
    def get_by_slug(slug):
        return Shop.objects.select_related("owner").filter(slug=slug).first()

    @staticmethod
    def get_by_id(shop_id):
        return Shop.objects.select_related("owner", "reviewed_by").filter(pk=shop_id).first()

    @staticmethod
    def list(approval_status=None, search=None, ordering=None):
        shops = Shop.objects.select_related("owner", "reviewed_by")
        if approval_status:
            shops = shops.filter(approval_status=approval_status)
        else:
            shops = shops.exclude(approval_status=ShopApprovalStatus.CLOSED)
        if search:
            shops = shops.filter(name__icontains=search)
        return apply_ordering(shops, ORDERINGS, ordering)

    @staticmethod
    def update_fields(shop, changes):
        for field_name, value in changes.items():
            setattr(shop, field_name, value)
        shop.save(update_fields=[*changes, "updated_at"])
        return shop

    @staticmethod
    def update_status_if(shop_id, expected_statuses, target_status, **fields):
        updated_rows = Shop.objects.filter(
            pk=shop_id,
            approval_status__in=expected_statuses,
        ).update(approval_status=target_status, updated_at=timezone.now(), **fields)
        if updated_rows:
            catalog_cache.invalidate()
        return updated_rows == 1
