from django.urls import reverse

from src.shops_app.models import Shop
from src.users_app.models import User
from src.users_app.tests.helpers import STRONG_PASSWORD, ApiTestCase, create_user

CREATE_URL = reverse("shops:create")
MY_SHOP_URL = reverse("shops:my-shop")
SUBMIT_URL = reverse("shops:submit")
RESUBMIT_URL = reverse("shops:resubmit")
ADMIN_LIST_URL = reverse("shops:admin-list")

COMPLETE_SHOP_DETAILS = {
    "name": "Asha Handlooms",
    "description": "Handwoven cotton sarees",
    "business_email": "sales@ashahandlooms.example",
    "business_phone": "9876543210",
    "gst_number": "27AAPFU0939F1ZV",
    "address": "12 Weavers Lane",
    "city": "Pune",
    "state": "Maharashtra",
    "postal_code": "411001",
    "country": "IN",
}


def admin_url(shop_id, action=None):
    if action is None:
        return reverse("shops:admin-detail", args=[shop_id])
    return reverse(f"shops:admin-{action}", args=[shop_id])


def create_seller(email="seller@example.com"):
    return create_user(email=email, role=User.Role.SELLER, phone="9876543210")


def create_admin(email="admin@example.com"):
    return User.objects.create_superuser(email=email, password=STRONG_PASSWORD, first_name="Admin")


def create_shop(owner, approval_status=Shop.ApprovalStatus.DRAFT, **overrides):
    details = {**COMPLETE_SHOP_DETAILS, "gst_number": "", **overrides}
    fields = {"slug": f"shop-{owner.pk}", "approval_status": approval_status, **details}
    if approval_status == Shop.ApprovalStatus.REJECTED:
        fields.setdefault("rejection_reason", "Missing documents.")
    return Shop.objects.create(owner=owner, **fields)


class ShopApiTestCase(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.seller = create_seller()
        self.customer = create_user(email="customer@example.com")
        self.admin = create_admin()
