from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from src.cart_app.tests.helpers import CartApiTestCase
from src.shops_app.models import Shop, ShopApprovalStatus
from src.wishlist_app.models import WishlistItem

WISHLIST_URL = reverse("wishlist:collection")
PRODUCT_IDS_URL = reverse("wishlist:product-ids")


class WishlistTests(CartApiTestCase):

    def add(self, product):
        return self.client.post(WISHLIST_URL, {"product_id": product.id}, format="json")

    def remove(self, product):
        return self.client.delete(reverse("wishlist:item", args=[product.id]))

    def items(self):
        return self.client.get(WISHLIST_URL).data["data"]["results"]

    def test_customer_adds_views_and_removes_products(self):
        self.assertEqual(self.add(self.saree).status_code, 201)
        self.add(self.dupatta)

        self.assertEqual([item["product"]["id"] for item in self.items()], [self.dupatta.id, self.saree.id])
        ids = self.client.get(PRODUCT_IDS_URL).data["data"]["product_ids"]
        self.assertCountEqual(ids, [self.saree.id, self.dupatta.id])

        self.assertEqual(self.remove(self.saree).status_code, 200)
        self.assertEqual([item["product"]["id"] for item in self.items()], [self.dupatta.id])

    def test_adding_twice_keeps_one_entry(self):
        self.add(self.saree)

        self.assertEqual(self.add(self.saree).status_code, 200)
        self.assertEqual(WishlistItem.objects.count(), 1)

    def test_database_prevents_duplicates(self):
        WishlistItem.objects.create(customer=self.customer, product=self.saree)
        with self.assertRaises(IntegrityError), transaction.atomic():
            WishlistItem.objects.create(customer=self.customer, product=self.saree)

    def test_unavailable_products_stay_listed_and_are_marked(self):
        self.add(self.saree)
        self.add(self.dupatta)
        self.saree.is_active = False
        self.saree.save()
        Shop.objects.filter(pk=self.other_shop.pk).update(
            approval_status=ShopApprovalStatus.SUSPENDED,
            suspension_reason="Policy review",
            suspended_at=timezone.now(),
        )

        self.assertEqual([item["is_available"] for item in self.items()], [False, False])
        self.assertEqual(self.remove(self.saree).status_code, 200)

    def test_available_products_are_marked(self):
        self.add(self.saree)

        self.assertTrue(self.items()[0]["is_available"])

    def test_hidden_or_unknown_products_cannot_be_added(self):
        self.saree.is_active = False
        self.saree.save()

        self.assertEqual(self.add(self.saree).status_code, 404)
        self.assertEqual(self.client.post(WISHLIST_URL, {"product_id": 99999}, format="json").status_code, 404)
        self.assertEqual(self.client.post(WISHLIST_URL, {}, format="json").status_code, 400)

    def test_wishlists_are_private(self):
        self.add(self.saree)
        self.authenticate(self.other_customer)

        self.assertEqual(self.items(), [])
        self.assertEqual(self.remove(self.saree).status_code, 404)
        self.assertEqual(WishlistItem.objects.count(), 1)

    def test_only_customers_have_a_wishlist(self):
        for user in (self.seller, self.admin):
            with self.subTest(role=user.role):
                self.authenticate(user)
                self.assertEqual(self.client.get(WISHLIST_URL).status_code, 403)
                self.assertEqual(self.add(self.saree).status_code, 403)
