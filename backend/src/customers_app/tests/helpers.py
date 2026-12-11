from django.urls import reverse

from src.customers_app.models import Address
from src.shops_app.tests.helpers import create_seller
from src.users_app.tests.helpers import ApiTestCase, create_user

ADDRESSES_URL = reverse("addresses:list")

ADDRESS_PAYLOAD = {
    "full_name": "Asha Rao",
    "phone": "9876543210",
    "address_line1": "12 Lake Road",
    "address_line2": "Near the park",
    "city": "Pune",
    "state": "Maharashtra",
    "postal_code": "411001",
    "country": "IN",
    "address_type": "HOME",
}


def address_url(address_id, action=None):
    if action is None:
        return reverse("addresses:detail", args=[address_id])
    return reverse(f"addresses:{action}", args=[address_id])


def create_address(customer, is_default=False, **overrides):
    fields = {**ADDRESS_PAYLOAD, **overrides}
    return Address.objects.create(customer=customer, is_default=is_default, **fields)


class CustomerApiTestCase(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.customer = create_user(email="customer@example.com")
        self.other_customer = create_user(email="other.customer@example.com")
        self.seller = create_seller()
