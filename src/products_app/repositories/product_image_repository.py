from src.products_app.models import ProductImage


class ProductImageRepository:

    @staticmethod
    def create(product_id, image_url, image_public_id, alt_text, is_primary):
        return ProductImage.objects.create(
            product_id=product_id,
            image=image_url,
            image_public_id=image_public_id,
            alt_text=alt_text,
            is_primary=is_primary,
        )

    @staticmethod
    def count_for_product(product_id):
        return ProductImage.objects.filter(product_id=product_id).count()

    @staticmethod
    def get_for_product(image_id, product_id):
        return ProductImage.objects.filter(pk=image_id, product_id=product_id).first()

    @staticmethod
    def clear_primary(product_id):
        ProductImage.objects.filter(product_id=product_id, is_primary=True).update(is_primary=False)

    @staticmethod
    def promote_oldest(product_id):
        oldest = ProductImage.objects.filter(product_id=product_id).order_by("created_at", "id").first()
        if oldest is not None:
            ProductImage.objects.filter(pk=oldest.pk).update(is_primary=True)

    @staticmethod
    def delete(image):
        image.delete()

    @staticmethod
    def is_referenced_by_orders(image):
        return image.product.order_items.filter(product_image=image.image).exists()
