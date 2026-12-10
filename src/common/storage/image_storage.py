from dataclasses import dataclass


class ImageFolder:
    PRODUCTS = "products"


@dataclass(frozen=True)
class StoredImage:
    image: str
    thumbnail: str = ""
    public_id: str = ""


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
