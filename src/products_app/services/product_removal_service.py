from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from src.common.storage.local_storage import LocalImageStorage
from src.inventory_app.repositories.inventory_repository import InventoryRepository
from src.products_app.exceptions import ProductNotArchived
from src.products_app.repositories.product_image_repository import ProductImageRepository
from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.product_image_service import stored_image_of
from src.products_app.services.product_service import ProductService


class RemovalResult:
    DELETED = "DELETED"
    ARCHIVED = "ARCHIVED"


class ProductRemovalService:

    def __init__(
        self,
        product_repository=ProductRepository,
        image_repository=ProductImageRepository,
        inventory_repository=InventoryRepository,
        product_service=None,
        image_storage=None,
    ):
        self._product_repository = product_repository
        self._image_repository = image_repository
        self._inventory_repository = inventory_repository
        self._product_service = product_service or ProductService()
        self._image_storage = image_storage or LocalImageStorage()

    def remove(self, owner, product_id):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        try:
            self._delete_without_history(product)
            return RemovalResult.DELETED
        except (ProtectedError, IntegrityError):
            self._product_repository.archive(product.id)
            return RemovalResult.ARCHIVED

    def restore(self, owner, product_id):
        self._product_service.ensure_can_manage(owner)
        product = self._product_service.get_my_product(owner, product_id)
        if not product.is_archived:
            raise ProductNotArchived()
        self._product_repository.restore(product.id)
        return self._product_repository.get_by_id(product.id)

    def _delete_without_history(self, product):
        with transaction.atomic():
            images = self._image_repository.list_for_product(product.id)
            self._inventory_repository.delete_for_product(product.id)
            self._product_repository.delete(product)
            for image in images:
                self._image_storage.delete_after_commit(stored_image_of(image))
