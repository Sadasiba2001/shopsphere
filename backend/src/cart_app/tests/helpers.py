from decimal import Decimal

from django.urls import reverse

from src.cart_app.models import Cart, CartItem
from src.inventory_app.tests.helpers import create_stocked_product
from src.products_app.tests.helpers import ProductApiTestCase, default_variant
from src.users_app.tests.helpers import create_user

CART_URL = reverse("cart:cart")
CART_ITEMS_URL = reverse("cart:items")
CART_CLEAR_URL = reverse("cart:clear")
CHECKOUT_PREVIEW_URL = reverse("cart:checkout-preview")


def cart_item_url(item_id):
    return reverse("cart:item-detail", args=[item_id])


def put_in_cart(customer, product, quantity, variant=None):
    cart, _ = Cart.objects.get_or_create(customer=customer)
    return CartItem.objects.create(
        cart=cart,
        product=product,
        variant=variant or default_variant(product),
        quantity=quantity,
    )


class CartApiTestCase(ProductApiTestCase):

    def setUp(self):
        super().setUp()
        self.other_customer = create_user(email="other.customer@example.com")
        self.saree = create_stocked_product(
            self.shop,
            self.category,
            sku="SAREE-1",
            quantity=10,
            price=Decimal("1500.00"),
            discount_price=Decimal("1199.99"),
        )
        self.dupatta = create_stocked_product(
            self.other_shop,
            self.category,
            sku="DUP-1",
            quantity=3,
            price=Decimal("450.50"),
        )
        self.authenticate(self.customer)
