from dataclasses import dataclass

from src.cart_app.exceptions import CheckoutItemsUnavailable, EmptyCart
from src.cart_app.services.cart_service import CartService
from src.customers_app.services.address_service import AddressService


@dataclass(frozen=True)
class CheckoutPreview:
    address: object
    summary: object


class CheckoutService:

    def __init__(self, cart_service=None, address_service=None):
        self._cart_service = cart_service or CartService()
        self._address_service = address_service or AddressService()

    def preview(self, customer, address_id):
        address = self._address_service.get_my_address(customer, address_id)
        summary = self._cart_service.get_my_cart(customer)
        if not summary.lines:
            raise EmptyCart()
        if summary.has_issues:
            raise CheckoutItemsUnavailable(summary.problems)
        return CheckoutPreview(address=address, summary=summary)
