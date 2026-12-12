from src.ai_app.tests.helpers import RECOMMENDATIONS_URL, AiApiTestCase, review_summary_url


class GuestAccessTests(AiApiTestCase):

    def test_guest_can_use_shopping_assistant(self):
        response = self.ask()

        self.assertEqual(response.status_code, 200, response.data)
        data = response.data["data"]
        self.assertEqual(data["reply"], "This saree is a good pick.")
        self.assertEqual(data["recommended_product_ids"], [self.saree.id])
        self.assertEqual(data["products"][0]["id"], self.saree.id)

    def test_guest_can_use_ai_product_search(self):
        response = self.search()

        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn(self.saree.id, [product["id"] for product in response.data["data"]["results"]])

    def test_guest_can_read_public_ai_endpoints(self):
        self.assertEqual(self.client.get(RECOMMENDATIONS_URL).status_code, 200)
        self.assertEqual(self.client.get(review_summary_url(self.saree.slug)).status_code, 200)


class CustomerAccessTests(AiApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.customer)

    def test_customer_can_use_shopping_assistant(self):
        response = self.ask()

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["recommended_product_ids"], [self.saree.id])

    def test_customer_can_use_ai_product_search(self):
        self.assertEqual(self.search().status_code, 200)


class StaffRestrictionTests(AiApiTestCase):

    def test_sellers_and_admins_cannot_use_customer_ai(self):
        for user in (self.seller, self.admin):
            with self.subTest(role=user.role):
                self.authenticate(user)

                self.assertEqual(self.ask().status_code, 403)
                self.assertEqual(self.search().status_code, 403)

        self.assertEqual(self.provider.calls, [])

    def test_sellers_and_admins_can_read_public_ai_endpoints(self):
        for user in (self.seller, self.admin):
            with self.subTest(role=user.role):
                self.authenticate(user)

                self.assertEqual(self.client.get(RECOMMENDATIONS_URL).status_code, 200)
                self.assertEqual(self.client.get(review_summary_url(self.saree.slug)).status_code, 200)

    def test_invalid_token_is_rejected_not_treated_as_guest(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")

        self.assertEqual(self.ask().status_code, 401)
        self.assertEqual(self.provider.calls, [])
