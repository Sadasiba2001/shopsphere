import logging
from dataclasses import dataclass

import cloudinary.uploader
import cloudinary.utils
from cloudinary.exceptions import BadRequest
from cloudinary.exceptions import Error as CloudinaryError
from django.conf import settings
from django.db import transaction

from src.common.storage.exceptions import ImageStorageError, ImageStorageNotConfigured, InvalidImage

logger = logging.getLogger(__name__)

ROOT_FOLDER = "shopsphere"
DELETED_RESULTS = frozenset({"ok", "not found"})


class ImageFolder:
    PRODUCTS = "products"


@dataclass(frozen=True)
class StoredImage:
    secure_url: str
    public_id: str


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


class CloudinaryImageStorage:

    def __init__(self, config=None):
        self._config = config or CloudinaryConfig.from_settings()

    def upload(self, uploaded_file, folder):
        options = self._config.request_options()
        uploaded_file.seek(0)
        try:
            result = cloudinary.uploader.upload(
                uploaded_file,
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
        return StoredImage(secure_url=result["secure_url"], public_id=result["public_id"])

    def delete(self, public_id):
        if not public_id:
            return True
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

    def delete_after_commit(self, public_id):
        if public_id:
            transaction.on_commit(lambda: self.delete(public_id))

    def store(self, uploaded_file, folder, persist):
        stored = self.upload(uploaded_file, folder)
        try:
            return persist(stored)
        except Exception:
            self.delete(stored.public_id)
            raise

    def replace(self, uploaded_file, folder, old_public_id, persist):
        result = self.store(uploaded_file, folder, persist)
        self.delete_after_commit(old_public_id)
        return result

    def secure_url(self, public_id):
        url, _ = cloudinary.utils.cloudinary_url(public_id, secure=True, cloud_name=self._config.cloud_name)
        return url
