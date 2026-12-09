from django.db import transaction

from src.common.storage.cloudinary_service import CloudinaryImageStorage, ImageFolder
from src.common.storage.media_files import delete_local_file
from src.products_app.exceptions import ProductImageLimitReached, ProductImageNotFound
from src.products_app.repositories.product_image_repository import ProductImageRepository
from src.products_app.services.product_service import ProductService

MAX_IMAGES_PER_PRODUCT = 8


class ProductImageService:

    def __init__(self, image_repository=ProductImageRepository, product_service=None, image_storage=None):
        self._image_repository = image_repository
        self._product_service = product_service or ProductService()
        self._image_storage = image_storage or CloudinaryImageStorage()

    def add_image(self, owner, product_id, image, alt_text="", is_primary=False):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        self._ensure_capacity(product.id)
        return self._image_storage.store(
            image,
            ImageFolder.PRODUCTS,
            lambda stored: self._save_image(product.id, stored, alt_text, is_primary),
        )

    def remove_image(self, owner, product_id, image_id):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        image = self._image_repository.get_for_product(image_id, product.id)
        if image is None:
            raise ProductImageNotFound()
        with transaction.atomic():
            keep_asset = self._image_repository.is_referenced_by_orders(image)
            self._image_repository.delete(image)
            if image.is_primary:
                self._image_repository.promote_oldest(product.id)
            if not keep_asset:
                self._schedule_cleanup(image)

    def _save_image(self, product_id, stored, alt_text, is_primary):
        with transaction.atomic():
            image_count = self._ensure_capacity(product_id)
            make_primary = is_primary or image_count == 0
            if make_primary:
                self._image_repository.clear_primary(product_id)
            return self._image_repository.create(product_id, stored.secure_url, stored.public_id, alt_text, make_primary)

    def _ensure_capacity(self, product_id):
        image_count = self._image_repository.count_for_product(product_id)
        if image_count >= MAX_IMAGES_PER_PRODUCT:
            raise ProductImageLimitReached()
        return image_count

    def _schedule_cleanup(self, image):
        if image.image_public_id:
            self._image_storage.delete_after_commit(image.image_public_id)
            return
        file_name = image.image
        transaction.on_commit(lambda: delete_local_file(file_name))
