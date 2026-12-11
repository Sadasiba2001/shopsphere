import logging
from dataclasses import dataclass
from io import BytesIO

import cloudinary.uploader
import cloudinary.utils
from cloudinary.exceptions import BadRequest
from cloudinary.exceptions import Error as CloudinaryError
from django.conf import settings

from src.common.storage.exceptions import ImageStorageError, ImageStorageNotConfigured, InvalidImage
from src.common.storage.image_storage import ImageStorage, StoredImage

logger = logging.getLogger(__name__)

ROOT_FOLDER = "shopsphere"
DELETED_RESULTS = frozenset({"ok", "not found"})


@dataclass(frozen=True)
class CloudinaryConfig:
    cloud_name: str
    api_key: str
    api_secret: str
    timeout: int

    @classmethod
    def from_settings(cls):
        return cls(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
            timeout=settings.CLOUDINARY_TIMEOUT,
        )

    def request_options(self):
        if not (self.cloud_name and self.api_key and self.api_secret):
            raise ImageStorageNotConfigured()
        return {
            "cloud_name": self.cloud_name,
            "api_key": self.api_key,
            "api_secret": self.api_secret,
            "timeout": self.timeout,
        }


class CloudinaryImageStorage(ImageStorage):

    def __init__(self, config=None):
        self._config = config or CloudinaryConfig.from_settings()

    def save(self, processed_image, folder):
        options = self._config.request_options()
        try:
            result = cloudinary.uploader.upload(
                BytesIO(processed_image.content),
                folder=f"{ROOT_FOLDER}/{folder}",
                resource_type="image",
                unique_filename=True,
                overwrite=False,
                **options,
            )
        except BadRequest as error:
            logger.warning("Cloudinary rejected an image upload to %s", folder)
            raise InvalidImage() from error
        except CloudinaryError as error:
            logger.warning("Cloudinary image upload to %s failed: %s", folder, type(error).__name__)
            raise ImageStorageError() from error
        return StoredImage(
            image=result["secure_url"],
            thumbnail=self._thumbnail_url(result),
            public_id=result["public_id"],
        )

    def delete(self, stored_image):
        public_id = stored_image.public_id
        try:
            result = cloudinary.uploader.destroy(
                public_id,
                resource_type="image",
                invalidate=True,
                **self._config.request_options(),
            )
        except (CloudinaryError, ImageStorageNotConfigured) as error:
            logger.warning("Cloudinary image %s could not be deleted: %s", public_id, type(error).__name__)
            return False
        if result.get("result") not in DELETED_RESULTS:
            logger.warning("Cloudinary image %s could not be deleted: %s", public_id, result.get("result"))
            return False
        return True

    def _thumbnail_url(self, upload_result):
        url, _ = cloudinary.utils.cloudinary_url(
            upload_result["public_id"],
            cloud_name=self._config.cloud_name,
            secure=True,
            version=upload_result.get("version"),
            format=upload_result.get("format"),
            width=settings.PRODUCT_IMAGE_THUMBNAIL_DIMENSION,
            height=settings.PRODUCT_IMAGE_THUMBNAIL_DIMENSION,
            crop="lfill",
            quality="auto",
            fetch_format="auto",
        )
        return url
