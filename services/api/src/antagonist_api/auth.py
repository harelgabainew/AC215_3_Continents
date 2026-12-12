"""Firebase ID-token authentication with an explicit access policy.

The frontend signs users in with Google through Firebase Authentication and sends
the Firebase ID token as `Authorization: Bearer <token>`. Each protected request is
admitted only if the token is a valid RS256 Firebase ID token for this project and
its Google email is verified. AUTH_ACCESS_POLICY=public admits all such accounts;
the default allowlist policy additionally requires AUTH_ALLOWED_EMAILS membership.
With AUTH_MODE unset (Compose,
tests) nothing is checked. Token text never appears in logs or responses.
"""

import logging
import os
from dataclasses import dataclass
from time import time

import jwt

LOGGER = logging.getLogger(__name__)
AUTH_MODES = ("firebase",)
# Google's public keys for Firebase ID tokens, in JWK format.
FIREBASE_JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
# Tolerated clock difference between Google and this instance, in seconds.
LEEWAY = 30
MAX_TOKEN_BYTES = 8192
REQUIRED_CLAIMS = ("exp", "iat", "aud", "iss", "sub", "auth_time")
# Only Google accounts: the auth stack enables no other provider.
SIGN_IN_PROVIDER = "google.com"


class AuthError(Exception):
    """A request that must not reach the protected route; the message is safe to return."""

    def __init__(self, status, code, message, reason):
        super().__init__(message)
        self.status, self.code, self.message, self.reason = status, code, message, reason


def _unauthorized(reason):
    return AuthError(401, "UNAUTHENTICATED", "Sign in again and retry.", reason)


def _forbidden(reason, message="This account is not allowed to use the API."):
    return AuthError(403, "FORBIDDEN", message, reason)


@dataclass(frozen=True)
class AuthSettings:
    mode: str | None = None
    project_id: str | None = None
    allowed_emails: frozenset[str] = frozenset()
    access_policy: str = "allowlist"

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        mode = (env.get("AUTH_MODE") or "").strip().lower() or None
        if mode and mode not in AUTH_MODES:
            raise ValueError("AUTH_MODE must be blank or firebase")
        project_id = (env.get("FIREBASE_PROJECT_ID") or "").strip() or None
        if mode and not project_id:
            raise ValueError("AUTH_MODE=firebase requires FIREBASE_PROJECT_ID")
        allowed = frozenset(
            email.strip().lower()
            for email in (env.get("AUTH_ALLOWED_EMAILS") or "").split(",")
            if email.strip()
        )
        policy = (env.get("AUTH_ACCESS_POLICY") or "allowlist").strip().lower()
        if policy not in {"allowlist", "public"}:
            raise ValueError("AUTH_ACCESS_POLICY must be allowlist or public")
        if mode and policy == "allowlist" and not allowed:
            LOGGER.warning("auth_allowlist_empty")
        return cls(mode, project_id, allowed, policy)


class FirebaseVerifier:
    """Verifies Firebase ID tokens against Google's published (cached) keys."""

    def __init__(self, project_id, *, key_for=None, clock=time):
        self.project_id = project_id
        self.issuer = f"https://securetoken.google.com/{project_id}"
        self.clock = clock
        if key_for is None:
            # Keys are cached for an hour; an unknown key ID refetches the set once,
            # which covers Google's key rotation.
            client = jwt.PyJWKClient(FIREBASE_JWKS_URL, cache_jwk_set=True, lifespan=3600, timeout=5)
            key_for = lambda token: client.get_signing_key_from_jwt(token).key  # noqa: E731
        self.key_for = key_for

    def verify(self, token):
        if len(token) > MAX_TOKEN_BYTES:
            raise _unauthorized("token_too_large")
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") != "RS256" or not header.get("kid"):
                raise _unauthorized("unexpected_header")
            claims = jwt.decode(
                token,
                self.key_for(token),
                algorithms=["RS256"],
                audience=self.project_id,
                issuer=self.issuer,
                leeway=LEEWAY,
                options={"require": list(REQUIRED_CLAIMS)},
            )
        except jwt.PyJWKClientConnectionError:
            raise AuthError(
                503, "DEPENDENCY_UNAVAILABLE",
                "Sign-in could not be checked right now. Retry shortly.", "keys_unavailable",
            ) from None
        except jwt.PyJWKClientError:
            raise _unauthorized("unknown_key") from None
        except jwt.ExpiredSignatureError:
            raise _unauthorized("expired") from None
        except jwt.InvalidTokenError:
            raise _unauthorized("invalid_token") from None
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject or len(subject) > 128:
            raise _unauthorized("invalid_subject")
        auth_time = claims.get("auth_time")
        if not isinstance(auth_time, (int, float)) or auth_time > self.clock() + LEEWAY:
            raise _unauthorized("invalid_auth_time")
        return claims


class Authenticator:
    """Checks one request's bearer token; a no-op when AUTH_MODE is unset."""

    def __init__(self, settings: AuthSettings, verifier: FirebaseVerifier | None = None):
        self.settings = settings
        self.verifier = verifier
        if settings.mode and verifier is None:
            self.verifier = FirebaseVerifier(settings.project_id)

    @property
    def enabled(self):
        return self.settings.mode is not None

    def check(self, authorization):
        """Return the verified claims (None when disabled), or raise AuthError."""
        if not self.enabled:
            return None
        scheme, _, token = (authorization or "").partition(" ")
        token = token.strip()
        if scheme.lower() != "bearer" or not token:
            raise _unauthorized("missing_token")
        claims = self.verifier.verify(token)
        provider = (claims.get("firebase") or {}).get("sign_in_provider")
        if provider != SIGN_IN_PROVIDER:
            raise _forbidden("wrong_provider", "Sign in with a Google account.")
        email = claims.get("email")
        if claims.get("email_verified") is not True or not isinstance(email, str) or not email.strip():
            raise _forbidden("email_unverified", "A verified Google account email is required.")
        if self.settings.access_policy != "public" and email.strip().lower() not in self.settings.allowed_emails:
            raise _forbidden("not_allowed")
        return claims
