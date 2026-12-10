from dataclasses import dataclass

from django.db import transaction


class ImageFolder:
    PRODUCTS = "products"


@dataclass(frozen=True)
class StoredImage:
    image: str
    thumbnail: str = ""


class ImageStorage:

    def save(self, processed_image, folder):
        raise NotImplementedError

    def delete(self, stored_image):
        raise NotImplementedError

    def store(self, processed_image, folder, persist):
        stored_image = self.save(processed_image, folder)
        try:
            return persist(stored_image)
        except Exception:
            self.delete(stored_image)
            raise

    def delete_after_commit(self, stored_image):
        transaction.on_commit(lambda: self.delete(stored_image))
