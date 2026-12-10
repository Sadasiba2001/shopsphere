from src.products_app.exceptions import ProductNotFound
from src.products_app.repositories.product_repository import ProductRepository
from src.wishlist_app.exceptions import WishlistItemNotFound
from src.wishlist_app.repositories.wishlist_repository import WishlistRepository


class WishlistService:

    def __init__(self, wishlist_repository=WishlistRepository, product_repository=ProductRepository):
        self._wishlist_repository = wishlist_repository
        self._product_repository = product_repository

    def list_items(self, customer):
        return self._wishlist_repository.list_for_customer(customer.id)

    def list_product_ids(self, customer):
        return self._wishlist_repository.product_ids(customer.id)

    def add_product(self, customer, product_id):
        if self._product_repository.get_visible_by_id(product_id) is None:
            raise ProductNotFound()
        _, created = self._wishlist_repository.add(customer.id, product_id)
        return self._wishlist_repository.get(customer.id, product_id), created

    def remove_product(self, customer, product_id):
        if not self._wishlist_repository.remove(customer.id, product_id):
            raise WishlistItemNotFound()
