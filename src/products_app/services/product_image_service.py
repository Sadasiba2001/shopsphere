from django.db import transaction

from src.products_app.exceptions import ProductImageLimitReached, ProductImageNotFound
from src.products_app.repositories.product_image_repository import ProductImageRepository
from src.products_app.services.product_service import ProductService

MAX_IMAGES_PER_PRODUCT = 8


class ProductImageService:

    def __init__(self, image_repository=ProductImageRepository, product_service=None):
        self._image_repository = image_repository
        self._product_service = product_service or ProductService()

    def add_image(self, owner, product_id, image, alt_text="", is_primary=False):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        with transaction.atomic():
            image_count = self._image_repository.count_for_product(product.id)
            if image_count >= MAX_IMAGES_PER_PRODUCT:
                raise ProductImageLimitReached()
            make_primary = is_primary or image_count == 0
            if make_primary:
                self._image_repository.clear_primary(product.id)
            return self._image_repository.create(product.id, image, alt_text, make_primary)

    def remove_image(self, owner, product_id, image_id):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        image = self._image_repository.get_for_product(image_id, product.id)
        if image is None:
            raise ProductImageNotFound()
        storage, file_name, was_primary = image.image.storage, image.image.name, image.is_primary
        with transaction.atomic():
            self._image_repository.delete(image)
            if was_primary:
                self._image_repository.promote_oldest(product.id)
            transaction.on_commit(lambda: storage.delete(file_name))
