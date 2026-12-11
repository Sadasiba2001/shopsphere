from src.products_app.exceptions import ProductArchived, ProductNotFound
from src.products_app.repositories.product_repository import ProductRepository


class AdminProductService:

    def __init__(self, product_repository=ProductRepository):
        self._product_repository = product_repository

    def list_products(self, filters):
        return self._product_repository.list_all(filters)

    def get_product(self, product_id):
        product = self._product_repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFound()
        return product

    def set_product_active(self, product_id, is_active):
        product = self.get_product(product_id)
        if product.is_archived:
            raise ProductArchived()
        self._product_repository.set_active(product.id, is_active)
        return self.get_product(product.id)
