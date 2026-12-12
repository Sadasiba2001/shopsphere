from django.test import SimpleTestCase

from src.ai_app.services.text_safety import mask_contact_details


class ContactMaskingTests(SimpleTestCase):

    def test_phone_numbers_next_to_punctuation_are_masked(self):
        for text in ("Call 9123456789, now", "Call 9123456789.", "Call +91 91234 56789!", "(9123456789)"):
            with self.subTest(text=text):
                self.assertIn("[phone removed]", mask_contact_details(text))

    def test_prices_and_decimals_are_not_masked(self):
        for text in ("Only ₹1,00,000 today", "Costs 12345678901.50 in total", "Was 1,234567890123"):
            with self.subTest(text=text):
                self.assertEqual(mask_contact_details(text), text)

    def test_emails_and_links_are_masked(self):
        masked = mask_contact_details("Mail owner@evil.example or visit https://evil.example/deal")

        self.assertEqual(masked, "Mail [email removed] or visit [link removed]")
