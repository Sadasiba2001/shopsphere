from django.test import SimpleTestCase, override_settings

from src.notifications_app.services.email_notifications import (
    PASSWORD_RESET_SUBJECT,
    SHOP_APPROVED_SUBJECT,
    SHOP_REJECTED_SUBJECT,
    WELCOME_SUBJECT,
    EmailNotifications,
)
from src.notifications_app.services.email_service import EmailResult
from src.shops_app.models import Shop
from src.users_app.models import User

FRONTEND_URL = "https://shop.example.com"


class RecordingEmailService:

    def __init__(self):
        self.sent = []

    def send(self, to, subject, html, text=None, event_type=None):
        self.sent.append({"to": to, "subject": subject, "html": html, "text": text, "event_type": event_type})
        return EmailResult(success=True, message_id="email_123")


@override_settings(FRONTEND_BASE_URL=FRONTEND_URL)
class EmailNotificationsTests(SimpleTestCase):

    def setUp(self):
        self.email_service = RecordingEmailService()
        self.notifications = EmailNotifications(self.email_service)
        self.seller = User(email="ravi@example.com", first_name="Ravi", role=User.Role.SELLER)

    def last_email(self):
        return self.email_service.sent[-1]

    def test_customer_welcome_email(self):
        customer = User(email="asha@example.com", first_name="Asha", role=User.Role.CUSTOMER)

        result = self.notifications.send_welcome(customer)

        self.assertTrue(result.success)
        email = self.last_email()
        self.assertEqual(email["to"], "asha@example.com")
        self.assertEqual(email["subject"], WELCOME_SUBJECT)
        self.assertIn("Hello Asha,", email["html"])
        self.assertIn("Haatika", email["html"])
        self.assertIn(FRONTEND_URL, email["html"])
        self.assertIn("browse products", email["html"])
        self.assertNotIn("set up your shop", email["html"])

    def test_seller_welcome_email_mentions_shop_setup(self):
        self.notifications.send_welcome(self.seller)

        self.assertIn("set up your shop", self.last_email()["html"])

    def test_dynamic_values_are_escaped(self):
        customer = User(email="x@example.com", first_name="<script>alert(1)</script>", role=User.Role.CUSTOMER)

        self.notifications.send_welcome(customer)

        html = self.last_email()["html"]
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_password_reset_email_contains_link_and_expiry(self):
        link = "https://shop.example.com/reset-password?uid=MQ&token=abc"

        self.notifications.send_password_reset(self.seller, link, 60)

        email = self.last_email()
        self.assertEqual(email["subject"], PASSWORD_RESET_SUBJECT)
        self.assertIn(link, email["text"])
        self.assertIn("60 minutes", email["text"])
        self.assertIn("uid=MQ&amp;token=abc", email["html"])
        self.assertIn("60 minutes", email["html"])

    def test_shop_approved_email(self):
        shop = Shop(owner=self.seller, name="Asha & Sons Handlooms")

        self.notifications.send_shop_approved(shop)

        email = self.last_email()
        self.assertEqual(email["to"], "ravi@example.com")
        self.assertEqual(email["subject"], SHOP_APPROVED_SUBJECT)
        self.assertIn("Hello Ravi,", email["html"])
        self.assertIn("Asha &amp; Sons Handlooms", email["html"])
        self.assertIn("approved", email["html"])

    def test_shop_rejected_email_includes_escaped_reason(self):
        shop = Shop(owner=self.seller, name="Ravi Crafts", rejection_reason="GST <certificate> is unreadable.")

        self.notifications.send_shop_rejected(shop)

        email = self.last_email()
        self.assertEqual(email["to"], "ravi@example.com")
        self.assertEqual(email["subject"], SHOP_REJECTED_SUBJECT)
        self.assertIn("Ravi Crafts", email["html"])
        self.assertIn("GST &lt;certificate&gt; is unreadable.", email["html"])
        self.assertIn("resubmit", email["html"])
