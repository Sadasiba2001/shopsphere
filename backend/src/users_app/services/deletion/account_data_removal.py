import secrets

from django.contrib.auth.hashers import make_password
from django.utils import timezone

from src.cart_app.repositories.cart_repository import CartRepository
from src.customers_app.repositories.address_repository import AddressRepository
from src.products_app.repositories.product_repository import ProductRepository
from src.reviews_app.repositories.review_repository import ReviewRepository
from src.shops_app.models import ShopApprovalStatus
from src.shops_app.repositories.shop_repository import ShopRepository
from src.users_app.repositories.google_account_repository import GoogleAccountRepository
from src.users_app.repositories.user_repository import UserRepository
from src.wishlist_app.repositories.wishlist_repository import WishlistRepository

DELETED_USER_NAME = "Deleted user"
DELETED_EMAIL_DOMAIN = "deleted.invalid"


class AccountDataRemoval:

    def __init__(
        self,
        user_repository=UserRepository,
        address_repository=AddressRepository,
        cart_repository=CartRepository,
        wishlist_repository=WishlistRepository,
        review_repository=ReviewRepository,
        product_repository=ProductRepository,
        shop_repository=ShopRepository,
        google_repository=GoogleAccountRepository,
    ):
        self._user_repository = user_repository
        self._address_repository = address_repository
        self._cart_repository = cart_repository
        self._wishlist_repository = wishlist_repository
        self._review_repository = review_repository
        self._product_repository = product_repository
        self._shop_repository = shop_repository
        self._google_repository = google_repository

    def remove(self, user, shop):
        self._remove_customer_data(user.id)
        if shop is not None:
            self._product_repository.archive_all_for_shop(shop.id)
            self._shop_repository.update_fields(shop, {"approval_status": ShopApprovalStatus.CLOSED})
        self._google_repository.delete_for_user(user.id)
        self._anonymize(user)

    def _remove_customer_data(self, customer_id):
        self._address_repository.delete_all_for_customer(customer_id)
        self._cart_repository.delete_for_customer(customer_id)
        self._wishlist_repository.delete_all_for_customer(customer_id)
        self._review_repository.erase_deleted_content(customer_id)

    def _anonymize(self, user):
        self._user_repository.update_fields(user, {
            "email": f"deleted-{user.id}-{secrets.token_hex(8)}@{DELETED_EMAIL_DOMAIN}",
            "first_name": DELETED_USER_NAME,
            "last_name": "",
            "phone": "",
            "password": make_password(None),
            "is_active": False,
            "suspended_at": None,
            "status_reason": "",
            "last_login": None,
            "deleted_at": timezone.now(),
        })
