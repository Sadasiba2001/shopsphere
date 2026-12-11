import logging
import uuid

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone

from src.common.storage.exceptions import ImageStorageError
from src.common.storage.image_processing import OUTPUT_EXTENSION
from src.common.storage.image_storage import ImageStorage, StoredImage

logger = logging.getLogger(__name__)


class LocalImageStorage(ImageStorage):

    def save(self, processed_image, folder):
        base_name = f"{folder}/{timezone.now():%Y/%m}/{uuid.uuid4().hex}"
        image_name = self._write(f"{base_name}{OUTPUT_EXTENSION}", processed_image.content)
        try:
            thumbnail_name = self._write(f"{base_name}_thumb{OUTPUT_EXTENSION}", processed_image.thumbnail)
        except ImageStorageError:
            self._remove(image_name)
            raise
        return StoredImage(image=image_name, thumbnail=thumbnail_name)

    def delete(self, stored_image):
        results = [self._remove(name) for name in (stored_image.image, stored_image.thumbnail) if name]
        return all(results)

    @staticmethod
    def _write(name, content):
        try:
            return default_storage.save(name, ContentFile(content))
        except OSError as error:
            logger.warning("Local image could not be written: %s", type(error).__name__)
            raise ImageStorageError() from error

    @staticmethod
    def _remove(name):
        try:
            default_storage.delete(name)
        except OSError as error:
            logger.warning("Local image %s could not be deleted: %s", name, type(error).__name__)
            return False
        return True
