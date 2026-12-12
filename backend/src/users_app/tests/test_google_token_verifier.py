import time
from unittest import mock

from django.test import SimpleTestCase
from google.auth.exceptions import InvalidValue, TransportError

from src.users_app.exceptions import GoogleSignInUnavailable, InvalidGoogleToken
from src.users_app.services.google_token_verifier import GoogleTokenVerifier

CLIENT_ID = "test-client.apps.googleusercontent.com"
TOKEN = "header.payload.signature"
VERIFY_PATH = "src.users_app.services.google_token_verifier.id_token.verify_oauth2_token"


def claims(**overrides):
    return {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": "1234567890",
        "email": "Asha.Rao@Gmail.com",
        "email_verified": True,
        "given_name": "Asha",
        "family_name": "Rao",
        "exp": int(time.time()) + 600,
        **overrides,
    }


class GoogleTokenVerifierTests(SimpleTestCase):

    def setUp(self):
        self.verifier = GoogleTokenVerifier(client_id=CLIENT_ID, timeout=5)

    def test_valid_token_is_checked_against_the_client_id(self):
        with mock.patch(VERIFY_PATH, return_value=claims()) as verify:
            identity = self.verifier.verify(TOKEN)

        self.assertEqual(verify.call_args.args[0], TOKEN)
        self.assertEqual(verify.call_args.args[2], CLIENT_ID)
        self.assertEqual(identity.subject, "1234567890")
        self.assertEqual(identity.email, "asha.rao@gmail.com")
        self.assertTrue(identity.email_verified)
        self.assertEqual((identity.first_name, identity.last_name), ("Asha", "Rao"))

    def test_expired_bad_signature_or_wrong_audience_is_rejected(self):
        for error in (ValueError("Token expired"), ValueError("Could not verify token signature."),
                      InvalidValue("Token has wrong audience")):
            with self.subTest(error=error), mock.patch(VERIFY_PATH, side_effect=error):
                with self.assertRaises(InvalidGoogleToken):
                    self.verifier.verify(TOKEN)

    def test_wrong_issuer_is_rejected(self):
        with mock.patch(VERIFY_PATH, return_value=claims(iss="https://evil.example")):
            with self.assertRaises(InvalidGoogleToken):
                self.verifier.verify(TOKEN)

    def test_token_without_subject_or_email_is_rejected(self):
        for missing in ("sub", "email"):
            with self.subTest(missing=missing), mock.patch(VERIFY_PATH, return_value=claims(**{missing: ""})):
                with self.assertRaises(InvalidGoogleToken):
                    self.verifier.verify(TOKEN)

    def test_email_verified_must_be_exactly_true(self):
        with mock.patch(VERIFY_PATH, return_value=claims(email_verified="true")):
            self.assertFalse(self.verifier.verify(TOKEN).email_verified)

    def test_missing_client_id_disables_google_sign_in(self):
        with mock.patch(VERIFY_PATH) as verify, self.assertRaises(GoogleSignInUnavailable):
            GoogleTokenVerifier(client_id="").verify(TOKEN)

        verify.assert_not_called()

    def test_unreachable_google_keys_are_reported_as_unavailable(self):
        with mock.patch(VERIFY_PATH, side_effect=TransportError("timeout")):
            with self.assertRaises(GoogleSignInUnavailable):
                self.verifier.verify(TOKEN)

    def test_rejected_tokens_are_not_logged(self):
        with mock.patch(VERIFY_PATH, side_effect=ValueError(f"bad token {TOKEN}")), self.assertLogs(
            "src.users_app.services.google_token_verifier", level="INFO"
        ) as logs, self.assertRaises(InvalidGoogleToken):
            self.verifier.verify(TOKEN)

        self.assertNotIn(TOKEN, "\n".join(logs.output))
