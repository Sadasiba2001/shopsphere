from contextlib import contextmanager

from django.db import transaction

from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.product_service import ProductService
from src.products_app.services.product_variant_service import ProductVariantService


class SellerVariantService:

    def __init__(self, product_repository=ProductRepository, product_service=None, variant_service=None):
        self._product_repository = product_repository
        self._product_service = product_service or ProductService()
        self._variant_service = variant_service or ProductVariantService()

    def add(self, owner, product_id, options):
        with self._locked_product(owner, product_id) as product:
            self._variant_service.add(product.id, options, owner)
        return self._product_repository.get_by_id(product.id)

    def set_active(self, owner, product_id, variant_id, is_active):
        with self._locked_product(owner, product_id) as product:
            self._variant_service.set_active(product.id, variant_id, is_active, owner)
        return self._product_repository.get_by_id(product.id)

    def remove(self, owner, product_id, variant_id):
        with self._locked_product(owner, product_id) as product:
            is_deleted = self._variant_service.remove(product.id, variant_id, owner)
        return self._product_repository.get_by_id(product.id), is_deleted

    @contextmanager
    def _locked_product(self, owner, product_id):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        with transaction.atomic():
            self._product_repository.lock(product.id)
            yield product
