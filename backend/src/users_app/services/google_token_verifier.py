import logging
from dataclasses import dataclass

from django.conf import settings
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from src.users_app.exceptions import GoogleSignInUnavailable, InvalidGoogleToken

logger = logging.getLogger(__name__)

GOOGLE_ISSUERS = frozenset({"accounts.google.com", "https://accounts.google.com"})
NAME_LIMIT = 100


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    email_verified: bool
    first_name: str
    last_name: str


class TimedRequest(Request):

    def __init__(self, timeout, session=None):
        super().__init__(session)
        self._timeout = timeout

    def __call__(self, url, method="GET", body=None, headers=None, timeout=None, **kwargs):
        return super().__call__(url, method, body, headers, timeout or self._timeout, **kwargs)


class GoogleTokenVerifier:

    def __init__(self, client_id=None, timeout=None):
        self._client_id = settings.GOOGLE_CLIENT_ID if client_id is None else client_id
        self._timeout = settings.GOOGLE_REQUEST_TIMEOUT if timeout is None else timeout

    def verify(self, token):
        if not self._client_id:
            raise GoogleSignInUnavailable()
        try:
            claims = id_token.verify_oauth2_token(token, TimedRequest(self._timeout), self._client_id)
        except TransportError as error:
            logger.warning("Google signing keys could not be fetched.")
            raise GoogleSignInUnavailable() from error
        except (ValueError, GoogleAuthError) as error:
            logger.info("Google ID token rejected: %s", type(error).__name__)
            raise InvalidGoogleToken() from error
        return self._identity(claims)

    @staticmethod
    def _identity(claims):
        subject, email = claims.get("sub"), claims.get("email")
        if claims.get("iss") not in GOOGLE_ISSUERS or not subject or not email:
            raise InvalidGoogleToken()
        email = email.strip().lower()
        first_name = claims.get("given_name") or claims.get("name") or email.split("@")[0]
        return GoogleIdentity(
            subject=str(subject),
            email=email,
            email_verified=claims.get("email_verified") is True,
            first_name=first_name.strip()[:NAME_LIMIT],
            last_name=(claims.get("family_name") or "").strip()[:NAME_LIMIT],
        )
