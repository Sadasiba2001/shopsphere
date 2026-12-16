from src.common.catalog_cache import catalog_cache
from src.products_app.models import ProductImage


class ProductImageRepository:

    @staticmethod
    def create(product_id, stored_image, dimensions, alt_text, is_primary, color=""):
        return ProductImage.objects.create(
            product_id=product_id,
            image=stored_image.image,
            thumbnail=stored_image.thumbnail,
            image_public_id=stored_image.public_id,
            width=dimensions[0],
            height=dimensions[1],
            alt_text=alt_text,
            is_primary=is_primary,
            color=color,
        )

    @classmethod
    def replace_file(cls, image, stored_image, dimensions):
        return cls.update_fields(
            image,
            {
                "image": stored_image.image,
                "thumbnail": stored_image.thumbnail,
                "image_public_id": stored_image.public_id,
                "width": dimensions[0],
                "height": dimensions[1],
            },
        )

    @staticmethod
    def update_fields(image, changes):
        for field_name, value in changes.items():
            setattr(image, field_name, value)
        image.save(update_fields=list(changes))
        return image

    @staticmethod
    def list_for_product(product_id):
        return list(ProductImage.objects.filter(product_id=product_id))

    @staticmethod
    def count_for_product(product_id):
        return ProductImage.objects.filter(product_id=product_id).count()

    @staticmethod
    def get_for_product(image_id, product_id):
        return ProductImage.objects.filter(pk=image_id, product_id=product_id).first()

    @staticmethod
    def clear_primary(product_id):
        ProductImage.objects.filter(product_id=product_id, is_primary=True).update(is_primary=False)
        catalog_cache.invalidate()

    @staticmethod
    def promote_oldest(product_id):
        oldest = ProductImage.objects.filter(product_id=product_id).order_by("created_at", "id").first()
        if oldest is not None:
            ProductImage.objects.filter(pk=oldest.pk).update(is_primary=True)
            catalog_cache.invalidate()

    @staticmethod
    def delete(image):
        image.delete()

    @staticmethod
    def is_referenced_by_orders(image):
        return image.product.order_items.filter(product_image=image.image).exists()
