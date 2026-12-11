from django.db import IntegrityError, transaction

from src.cart_app.exceptions import CartChangedConcurrently, CartItemNotFound, ProductUnavailable
from src.cart_app.repositories.cart_repository import CartRepository
from src.cart_app.services.cart_pricing import LineStatus, price_line, summarize
from src.delivery_app.services.delivery_pricing_service import DeliveryPricingService
from src.inventory_app.exceptions import InsufficientStock
from src.inventory_app.services.order_stock_service import OrderStockService
from src.products_app.exceptions import VariantUnavailable
from src.products_app.repositories.product_repository import ProductRepository
from src.products_app.services.product_variant_service import ProductVariantService


class CartService:

    def __init__(
        self,
        cart_repository=CartRepository,
        product_repository=ProductRepository,
        stock_service=None,
        delivery_service=None,
    ):
        self._cart_repository = cart_repository
        self._product_repository = product_repository
        self._stock_service = stock_service or OrderStockService()
        self._delivery_service = delivery_service or DeliveryPricingService()

    def get_my_cart(self, customer):
        cart = self._cart_repository.get_or_create(customer.id)
        items = self._cart_repository.list_items(cart.id)
        visible_ids = self._product_repository.visible_ids([item.product_id for item in items])
        lines = [price_line(item, self._status_of(item, visible_ids)) for item in items]
        return summarize(lines, self._delivery_service.charge_for)

    def add_item(self, customer, product_id, quantity, variant_id=None):
        product = self._product_repository.get_visible_by_id(product_id)
        if product is None:
            raise ProductUnavailable()
        variant = ProductVariantService.choose(product, variant_id)
        try:
            with transaction.atomic():
                cart = self._cart_repository.get_or_create(customer.id)
                item = self._cart_repository.get_item_for_variant(cart.id, variant.id)
                new_quantity = quantity + (item.quantity if item else 0)
                self._ensure_stock(variant.id, new_quantity)
                if item is None:
                    self._cart_repository.create_item(cart.id, variant, new_quantity)
                else:
                    self._cart_repository.set_quantity(item, new_quantity)
                self._cart_repository.touch(cart.id)
        except IntegrityError as error:
            raise CartChangedConcurrently() from error
        return self.get_my_cart(customer)

    def update_item(self, customer, item_id, quantity):
        item = self._get_my_item(customer, item_id)
        if self._product_repository.get_visible_by_id(item.product_id) is None:
            raise ProductUnavailable()
        if not item.variant.is_active:
            raise VariantUnavailable()
        self._ensure_stock(item.variant_id, quantity)
        with transaction.atomic():
            self._cart_repository.set_quantity(item, quantity)
            self._cart_repository.touch(item.cart_id)
        return self.get_my_cart(customer)

    def remove_item(self, customer, item_id):
        item = self._get_my_item(customer, item_id)
        with transaction.atomic():
            self._cart_repository.delete_item(item)
            self._cart_repository.touch(item.cart_id)
        return self.get_my_cart(customer)

    def clear(self, customer):
        cart = self._cart_repository.get_or_create(customer.id)
        with transaction.atomic():
            self._cart_repository.clear(cart.id)
            self._cart_repository.touch(cart.id)
        return self.get_my_cart(customer)

    def _get_my_item(self, customer, item_id):
        item = self._cart_repository.get_item_for_customer(item_id, customer.id)
        if item is None:
            raise CartItemNotFound()
        return item

    def _ensure_stock(self, variant_id, quantity):
        if not self._stock_service.has_sufficient_stock({variant_id: quantity}):
            raise InsufficientStock()

    def _status_of(self, item, visible_ids):
        if item.product_id not in visible_ids:
            return LineStatus.UNAVAILABLE
        if not item.variant.is_active:
            return LineStatus.OPTION_UNAVAILABLE
        if not self._stock_service.has_sufficient_stock({item.variant_id: item.quantity}):
            return LineStatus.INSUFFICIENT_STOCK
        return LineStatus.AVAILABLE
