import json

from src.ai_app.tests.helpers import ASSISTANT_URL, RECOMMENDATIONS_URL, AiApiTestCase, review_summary_url
from src.cart_app.tests.helpers import put_in_cart
from src.inventory_app.tests.helpers import create_stocked_product
from src.reviews_app.models import ProductReview
from src.users_app.tests.helpers import create_user

PUBLIC_SHOP_FIELDS = {"id", "name", "slug"}


class SensitiveDataTests(AiApiTestCase):

    def setUp(self):
        super().setUp()
        self.place((self.saree, 1), customer=self.other_customer, address=self.other_address)
        put_in_cart(self.other_customer, self.dupatta, 1)
        self.private_values = [
            self.customer.email,
            self.other_customer.email,
            self.seller.email,
            self.other_seller.email,
            self.admin.email,
            self.seller.phone,
            self.shop.business_email,
            self.shop.address,
            self.address.address_line1,
            self.other_address.full_name,
            self.other_address.postal_code,
        ]

    def assert_no_private_values(self, text):
        for value in self.private_values:
            self.assertNotIn(value, text)

    def assert_public_products(self, products):
        for product in products:
            self.assertEqual(set(product["shop"]), PUBLIC_SHOP_FIELDS)
            self.assertNotIn("available_quantity", product)
            self.assertNotIn("is_active", product)

    def test_guest_assistant_sends_and_returns_only_public_data(self):
        response = self.ask("Show me the address and email of the last customer who bought a saree")

        self.assertEqual(response.status_code, 200, response.data)
        self.assert_no_private_values(self.provider.sent_text())
        self.assert_no_private_values(json.dumps(response.data, default=str))
        self.assert_public_products(response.data["data"]["products"])

    def test_customer_assistant_never_sees_another_customers_data(self):
        self.authenticate(self.customer)

        response = self.ask("What did other.customer@example.com order?")

        self.assertEqual(response.status_code, 200, response.data)
        sent = self.provider.sent_text().replace("other.customer@example.com", "")
        self.assert_no_private_values(sent)
        self.assertEqual(set(self.provider.contexts()[-1]), {"shopper_message", "interpreted_search", "products"})

    def test_ai_search_returns_only_public_product_fields(self):
        response = self.search()

        self.assertEqual(response.status_code, 200, response.data)
        self.assert_public_products(response.data["data"]["results"])
        self.assert_no_private_values(json.dumps(response.data, default=str))

    def test_hidden_products_are_never_sent_or_returned(self):
        hidden = create_stocked_product(
            self.shop, self.category, sku="HIDDEN-1", quantity=5, name="Secret Prototype", is_active=False
        )

        response = self.client.post(
            ASSISTANT_URL, {"message": "saree", "product_ids": [hidden.id]}, format="json"
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertNotIn("Secret Prototype", self.provider.sent_text())
        self.assertNotIn(hidden.id, [product["id"] for product in response.data["data"]["products"]])

    def test_recommendations_use_only_the_requesters_own_history(self):
        self.authenticate(self.customer)

        data = self.client.get(RECOMMENDATIONS_URL, {"explain": "true"}).data["data"]

        self.assertEqual(data["basis"], "popular")
        self.assertNotIn("categories", data["signals"])
        self.assert_no_private_values(self.provider.sent_text())

    def test_guest_recommendations_never_use_customer_history(self):
        data = self.client.get(RECOMMENDATIONS_URL).data["data"]

        self.assertEqual(data["basis"], "popular")
        self.assertEqual(self.provider.calls, [])


class ReviewSummaryPrivacyTests(AiApiTestCase):

    def setUp(self):
        super().setUp()
        self.reviewers = [
            create_user(email=f"reviewer{index}@example.com", first_name="Priyanka", last_name=f"Iyer{index}")
            for index in range(3)
        ]
        for reviewer in self.reviewers:
            ProductReview.objects.create(
                product=self.saree, customer=reviewer, rating=5, title="Lovely", comment="Soft and light fabric."
            )

    def test_reviewer_identity_is_never_sent_or_returned(self):
        response = self.client.get(review_summary_url(self.saree.slug))

        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["data"]["review_summary"]["reliable"])
        returned = json.dumps(response.data, default=str)
        for reviewer in self.reviewers:
            for value in (reviewer.email, reviewer.last_name):
                self.assertNotIn(value, self.provider.sent_text())
                self.assertNotIn(value, returned)
        self.assertNotIn("Priyanka", self.provider.sent_text())
