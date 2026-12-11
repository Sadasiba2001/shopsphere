from django.utils import timezone

from src.cart_app.models import Cart, CartItem


class CartRepository:

    @staticmethod
    def get_or_create(customer_id):
        return Cart.objects.get_or_create(customer_id=customer_id)[0]

    @staticmethod
    def list_items(cart_id):
        return list(
            CartItem.objects.filter(cart_id=cart_id)
            .select_related("product", "product__shop", "product__category", "product__inventory")
            .prefetch_related("product__images")
        )

    @staticmethod
    def get_item_for_product(cart_id, product_id):
        return CartItem.objects.select_for_update().filter(cart_id=cart_id, product_id=product_id).first()

    @staticmethod
    def get_item_for_customer(item_id, customer_id):
        return CartItem.objects.filter(pk=item_id, cart__customer_id=customer_id).first()

    @staticmethod
    def create_item(cart_id, product_id, quantity):
        return CartItem.objects.create(cart_id=cart_id, product_id=product_id, quantity=quantity)

    @staticmethod
    def set_quantity(item, quantity):
        item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])
        return item

    @staticmethod
    def delete_item(item):
        item.delete()

    @staticmethod
    def clear(cart_id):
        CartItem.objects.filter(cart_id=cart_id).delete()

    @staticmethod
    def delete_for_customer(customer_id):
        Cart.objects.filter(customer_id=customer_id).delete()

    @staticmethod
    def touch(cart_id):
        Cart.objects.filter(pk=cart_id).update(updated_at=timezone.now())
