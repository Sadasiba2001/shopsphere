from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse

from src.orders_app.tests.helpers import OrderApiTestCase
from src.reviews_app.models import ProductReview, ReviewModeration

REVIEWS_URL = reverse("customer-reviews:collection")
SELLER_REVIEWS_URL = reverse("reviews:seller-list")
ADMIN_REVIEWS_URL = reverse("reviews:admin-list")


def review_url(review_id):
    return reverse("customer-reviews:detail", args=[review_id])


def moderation_url(review_id, action):
    return reverse(f"reviews:admin-{action}", args=[review_id])


class ReviewApiTestCase(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        self.order = self.place((self.saree, 1))
        self.advance(self.seller, self.order, "confirm", "process", "ship", "deliver")
        self.authenticate(self.customer)

    def submit(self, product=None, **body):
        body = {"product_id": (product or self.saree).id, "rating": 5, **body}
        return self.client.post(REVIEWS_URL, body, format="json")

    def add_review(self, **body):
        response = self.submit(**body)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]["review"]

    def product_reviews(self):
        self.client.force_authenticate(user=None)
        self.client.credentials()
        url = reverse("product-reviews:list", args=[self.saree.slug])
        return self.client.get(url).data["data"]["results"]

    def moderate(self, review_id, action, **body):
        self.authenticate(self.admin)
        return self.client.post(moderation_url(review_id, action), body, format="json")


class CustomerReviewTests(ReviewApiTestCase):

    def test_customer_reviews_a_delivered_product(self):
        self.add_review(rating=4, title="Lovely", comment="Soft cotton.")

        review = self.product_reviews()[0]
        self.assertEqual((review["rating"], review["title"], review["comment"]), (4, "Lovely", "Soft cotton."))
        self.assertNotIn("email", str(review))

    def test_product_that_was_not_delivered_cannot_be_reviewed(self):
        self.place((self.dupatta, 1))

        self.assertEqual(self.submit(self.dupatta).status_code, 403)
        self.authenticate(self.other_customer)
        self.assertEqual(self.submit().status_code, 403)
        self.assertFalse(ProductReview.objects.exists())

    def test_second_review_for_the_same_product_is_rejected(self):
        self.add_review()

        self.assertEqual(self.submit(rating=1).status_code, 409)
        self.assertEqual(ProductReview.objects.get().rating, 5)

    def test_database_prevents_duplicates_and_invalid_ratings(self):
        self.add_review()
        for rating, customer in ((5, self.customer), (0, self.other_customer), (6, self.other_customer)):
            with self.subTest(rating=rating), self.assertRaises((IntegrityError, ValidationError)):
                with transaction.atomic():
                    ProductReview.objects.create(product=self.saree, customer=customer, rating=rating)

    def test_invalid_input_is_rejected(self):
        for body in ({"rating": 0}, {"rating": 6}, {"rating": "x"}, {"comment": "a" * 2001}, {"is_active": True}):
            with self.subTest(body=body):
                self.assertEqual(self.submit(**body).status_code, 400)

    def test_customer_edits_and_deletes_own_review(self):
        review = self.add_review()

        updated = self.client.patch(review_url(review["id"]), {"rating": 2}, format="json")
        self.assertEqual(updated.data["data"]["review"]["rating"], 2)
        self.assertEqual(self.client.delete(review_url(review["id"])).status_code, 200)

        self.assertEqual(self.client.get(REVIEWS_URL).data["data"]["count"], 0)
        self.assertEqual(self.product_reviews(), [])

    def test_deleted_review_can_be_written_again(self):
        review = self.add_review(rating=1)
        self.client.delete(review_url(review["id"]))

        self.add_review(rating=3)

        self.assertEqual([entry["rating"] for entry in self.product_reviews()], [3])

    def test_customer_cannot_change_another_customers_review(self):
        review = self.add_review()
        self.authenticate(self.other_customer)

        self.assertEqual(self.client.patch(review_url(review["id"]), {"rating": 1}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(review_url(review["id"])).status_code, 404)

    def test_review_status_for_a_product(self):
        url = reverse("customer-reviews:product-status", args=[self.saree.id])
        self.assertEqual(self.client.get(url).data["data"], {"can_review": True, "review": None})

        self.add_review(rating=4)
        status = self.client.get(url).data["data"]
        self.assertFalse(status["can_review"])
        self.assertEqual(status["review"]["rating"], 4)

        self.authenticate(self.other_customer)
        self.assertFalse(self.client.get(url).data["data"]["can_review"])

    def test_product_shows_average_of_visible_reviews(self):
        self.add_review(rating=5)
        ProductReview.objects.create(product=self.saree, customer=self.other_customer, rating=4)
        hidden = ProductReview.objects.create(
            product=self.saree, customer=self.admin, rating=1, is_active=False
        )
        product = self.client.get(reverse("products:detail", args=[self.saree.slug])).data["data"]["product"]
        self.assertEqual((product["average_rating"], product["review_count"]), ("4.5", 2))

        self.assertFalse(hidden.is_active)
        unrated = self.client.get(reverse("products:detail", args=[self.dupatta.slug])).data["data"]["product"]
        self.assertEqual((unrated["average_rating"], unrated["review_count"]), (None, 0))


class SellerReviewTests(ReviewApiTestCase):

    def test_seller_sees_only_reviews_of_own_products(self):
        self.add_review(rating=4)

        for seller, count in ((self.seller, 1), (self.other_seller, 0)):
            with self.subTest(seller=seller.email):
                self.authenticate(seller)
                self.assertEqual(self.client.get(SELLER_REVIEWS_URL).data["data"]["count"], count)

    def test_seller_filters_by_rating(self):
        self.add_review(rating=4)
        self.authenticate(self.seller)

        self.assertEqual(self.client.get(SELLER_REVIEWS_URL, {"rating": 1}).data["data"]["count"], 0)
        self.assertEqual(self.client.get(SELLER_REVIEWS_URL, {"rating": 4}).data["data"]["count"], 1)

    def test_seller_cannot_change_moderate_or_delete_reviews(self):
        review = self.add_review()
        self.authenticate(self.seller)

        responses = (
            self.client.patch(review_url(review["id"]), {"rating": 5}, format="json"),
            self.client.delete(review_url(review["id"])),
            self.client.post(moderation_url(review["id"], "deactivate"), {"reason": "Bad"}, format="json"),
            self.client.get(ADMIN_REVIEWS_URL),
            self.submit(),
        )
        self.assertEqual({response.status_code for response in responses}, {403})


class AdminReviewTests(ReviewApiTestCase):

    def test_admin_deactivates_and_activates_with_audit_trail(self):
        review = self.add_review()

        hidden = self.moderate(review["id"], "deactivate", reason="Offensive language")
        self.assertEqual(hidden.status_code, 200, hidden.data)
        self.assertEqual(self.product_reviews(), [])
        restored = self.moderate(review["id"], "activate").data["data"]["review"]

        self.assertEqual(len(self.product_reviews()), 1)
        self.assertEqual([entry["is_active"] for entry in restored["moderations"]], [True, False])
        self.assertEqual(restored["moderations"][1]["reason"], "Offensive language")
        self.assertEqual(restored["moderations"][1]["moderated_by"]["id"], self.admin.id)

    def test_deactivation_requires_a_reason(self):
        review = self.add_review()

        self.assertEqual(self.moderate(review["id"], "deactivate").status_code, 400)
        self.assertEqual(self.moderate(review["id"], "deactivate", reason=" ").status_code, 400)
        self.assertFalse(ReviewModeration.objects.exists())

    def test_repeated_moderation_is_a_conflict(self):
        review = self.add_review()

        self.assertEqual(self.moderate(review["id"], "activate").status_code, 409)
        self.moderate(review["id"], "deactivate", reason="Spam")
        self.assertEqual(self.moderate(review["id"], "deactivate", reason="Spam").status_code, 409)
        self.assertEqual(ReviewModeration.objects.count(), 1)

    def test_rewriting_a_deactivated_review_does_not_publish_it(self):
        review = self.add_review()
        self.moderate(review["id"], "deactivate", reason="Spam")
        self.authenticate(self.customer)
        self.client.patch(review_url(review["id"]), {"comment": "Edited"}, format="json")
        self.client.delete(review_url(review["id"]))

        self.assertFalse(self.add_review(comment="Again")["is_active"])
        self.assertEqual(self.product_reviews(), [])

    def test_admin_filters_reviews(self):
        self.add_review(rating=2, comment="Colour faded")
        self.authenticate(self.admin)

        for query, count in (({"search": "faded"}, 1), ({"search": "none"}, 0), ({"is_active": "false"}, 0), ({"rating": 2}, 1)):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(ADMIN_REVIEWS_URL, query).data["data"]["count"], count)

    def test_customer_cannot_moderate(self):
        review = self.add_review()

        response = self.client.post(moderation_url(review["id"], "deactivate"), {"reason": "x"}, format="json")

        self.assertEqual(response.status_code, 403)
