from django.db import transaction

from src.common.storage.image_processing import ImageProcessor
from src.common.storage.image_storage import ImageFolder, StoredImage
from src.common.storage.storage_selection import delete_after_commit, get_image_storage
from src.products_app.exceptions import ProductImageLimitReached, ProductImageNotFound
from src.products_app.repositories.product_image_repository import ProductImageRepository
from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.product_service import ProductService

MAX_IMAGES_PER_PRODUCT = 8


def stored_image_of(image):
    return StoredImage(image=image.image, thumbnail=image.thumbnail, public_id=image.image_public_id)


class ProductImageService:

    def __init__(
        self,
        image_repository=ProductImageRepository,
        product_repository=ProductRepository,
        product_service=None,
        image_storage=None,
        image_processor=None,
    ):
        self._image_repository = image_repository
        self._product_repository = product_repository
        self._product_service = product_service or ProductService()
        self._image_storage = image_storage or get_image_storage()
        self._image_processor = image_processor or ImageProcessor()

    def add_image(self, owner, product_id, image, alt_text="", is_primary=False, color=""):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        self._ensure_capacity(product.id)
        processed_image = self._image_processor.process(image)
        return self._image_storage.store(
            processed_image,
            ImageFolder.PRODUCTS,
            lambda stored: self._create(product.id, stored, processed_image, alt_text, is_primary, color),
        )

    def update_image(self, owner, product_id, image_id, changes):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        with transaction.atomic():
            self._product_repository.lock(product.id)
            image = self._get_image(image_id, product.id)
            if changes.get("is_primary") and not image.is_primary:
                self._image_repository.clear_primary(product.id)
            return self._image_repository.update_fields(image, changes)

    def replace_image(self, owner, product_id, image_id, image):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        self._get_image(image_id, product.id)
        processed_image = self._image_processor.process(image)
        return self._image_storage.store(
            processed_image,
            ImageFolder.PRODUCTS,
            lambda stored: self._replace(product.id, image_id, stored, processed_image),
        )

    def remove_image(self, owner, product_id, image_id):
        product = self._product_service.get_my_manageable_product(owner, product_id)
        with transaction.atomic():
            self._product_repository.lock(product.id)
            image = self._get_image(image_id, product.id)
            self._schedule_cleanup(image)
            self._image_repository.delete(image)
            if image.is_primary:
                self._image_repository.promote_oldest(product.id)

    def _create(self, product_id, stored_image, processed_image, alt_text, is_primary, color):
        with transaction.atomic():
            self._product_repository.lock(product_id)
            make_primary = self._ensure_capacity(product_id) == 0 or is_primary
            if make_primary:
                self._image_repository.clear_primary(product_id)
            return self._image_repository.create(
                product_id,
                stored_image,
                (processed_image.width, processed_image.height),
                alt_text,
                make_primary,
                color,
            )

    def _replace(self, product_id, image_id, stored_image, processed_image):
        with transaction.atomic():
            self._product_repository.lock(product_id)
            image = self._get_image(image_id, product_id)
            self._schedule_cleanup(image)
            return self._image_repository.replace_file(
                image,
                stored_image,
                (processed_image.width, processed_image.height),
            )

    def _get_image(self, image_id, product_id):
        image = self._image_repository.get_for_product(image_id, product_id)
        if image is None:
            raise ProductImageNotFound()
        return image

    def _ensure_capacity(self, product_id):
        image_count = self._image_repository.count_for_product(product_id)
        if image_count >= MAX_IMAGES_PER_PRODUCT:
            raise ProductImageLimitReached()
        return image_count

    def _schedule_cleanup(self, image):
        if not self._image_repository.is_referenced_by_orders(image):
            delete_after_commit(stored_image_of(image))
