"""Google ID tokens from the Cloud Run metadata server, for private service-to-service calls.

The API's runtime service account signs each token; the receiving Cloud Run service
(ERE, RAG) verifies it before the request reaches the container. Token text never
appears in logs or errors.
"""

import base64
import json
import re
from threading import Lock
from time import monotonic, time

import httpx

AUTH_MODES = ("google-id-token",)
# Cloud Run/GCE metadata server; the API's runtime service account signs the ID token.
METADATA_IDENTITY_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"
TOKEN_REFRESH_MARGIN = 300
TOKEN_FALLBACK_LIFETIME = 600
MAX_TOKEN_BYTES = 16_384
JWT_PATTERN = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$")


class CredentialsUnavailable(Exception):
    """The metadata server did not provide a usable ID token; details stay private."""


def token_lifetime(token):
    """Seconds until the unverified JWT `exp`; the receiving service verifies the signature."""
    try:
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return float(claims["exp"]) - time()
    except (IndexError, KeyError, TypeError, ValueError):
        return None


def accept_token(response):
    """Return the token from a metadata response, or raise CredentialsUnavailable."""
    token = response.text.strip() if response.status_code == 200 and len(response.content) <= MAX_TOKEN_BYTES else ""
    if not JWT_PATTERN.fullmatch(token):
        raise CredentialsUnavailable
    return token


def cache_seconds(token):
    """How long to reuse a token: until shortly before `exp`, or a fixed fallback."""
    lifetime = token_lifetime(token)
    return TOKEN_FALLBACK_LIFETIME if lifetime is None else max(0, lifetime - TOKEN_REFRESH_MARGIN)


class IdentityTokens:
    """Synchronous, thread-safe ID-token cache keyed by audience (a service origin)."""

    def __init__(self, *, transport=None, clock=monotonic):
        self.transport, self.clock = transport, clock
        self._lock = Lock()
        self._cache = {}  # audience -> (token, monotonic refresh time)

    def get(self, audience, timeout):
        """Return a cached or freshly fetched token. Timeouts propagate as httpx.TimeoutException."""
        with self._lock:
            cached = self._cache.get(audience)
            if cached is not None and self.clock() < cached[1]:
                return cached[0]
            try:
                with httpx.Client(transport=self.transport, trust_env=False, follow_redirects=False) as client:
                    response = client.get(
                        METADATA_IDENTITY_URL, params={"audience": audience},
                        headers={"Metadata-Flavor": "Google"}, timeout=timeout,
                    )
            except httpx.TimeoutException:
                raise
            except httpx.HTTPError as error:
                raise CredentialsUnavailable from error
            token = accept_token(response)
            self._cache[audience] = (token, self.clock() + cache_seconds(token))
            return token

    def invalidate(self, audience):
        """Drop a token the service rejected (401/403), so the next call fetches a new one."""
        with self._lock:
            self._cache.pop(audience, None)
