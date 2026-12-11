from django.test import SimpleTestCase, override_settings

ALLOWED_ORIGIN = "https://shopsphere.example.com"
OTHER_ORIGIN = "https://evil.example.com"


@override_settings(CORS_ALLOWED_ORIGINS=[ALLOWED_ORIGIN])
class CorsTests(SimpleTestCase):

    def preflight(self, origin):
        return self.client.options(
            "/api/categories/",
            HTTP_ORIGIN=origin,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type",
        )

    def test_preflight_from_allowed_origin_is_permitted(self):
        response = self.preflight(ALLOWED_ORIGIN)

        self.assertEqual(response["Access-Control-Allow-Origin"], ALLOWED_ORIGIN)
        self.assertIn("authorization", response["Access-Control-Allow-Headers"])
        self.assertNotIn("Access-Control-Allow-Credentials", response)

    def test_preflight_from_other_origin_is_not_permitted(self):
        response = self.preflight(OTHER_ORIGIN)

        self.assertNotIn("Access-Control-Allow-Origin", response)
