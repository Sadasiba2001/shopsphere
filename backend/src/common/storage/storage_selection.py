from django.conf import settings
from django.db import transaction

from configure.env_config import ImageStorageProvider
from src.common.storage.cloudinary_service import CloudinaryImageStorage
from src.common.storage.local_storage import LocalImageStorage


def get_image_storage():
    if settings.PRODUCT_IMAGE_STORAGE == ImageStorageProvider.CLOUDINARY:
        return CloudinaryImageStorage()
    return LocalImageStorage()


def storage_holding(stored_image):
    return CloudinaryImageStorage() if stored_image.public_id else LocalImageStorage()


def delete_after_commit(stored_image):
    transaction.on_commit(lambda: storage_holding(stored_image).delete(stored_image))
