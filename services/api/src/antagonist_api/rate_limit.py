"""Atomic per-account/IP admission for routes that can start provider work.

Counters share the existing durable store across replicas. Polling/history and
cancellation remain available after a submission limit is reached. IP headers
are accepted only from explicitly trusted proxies, from the right-hand end.
"""
import hashlib
import ipaddress
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock
from time import time

from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from .auth import AuthError
from .jobs.settings import flag, integer
from .jobs.storage import FirestoreDocuments, SQLiteDocuments, StoreUnavailable


@dataclass(frozen=True)
class RateSettings:
    enabled: bool = False
    account: int = 20
    ip: int = 60
    seconds: int = 60
    proxy_hops: int = 0
    trusted_proxies: tuple = ()

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        hops = integer(env, "API_PROXY_HOPS", 0, 0, 8)
        proxies = tuple(ipaddress.ip_network(v.strip()) for v in env.get("API_TRUSTED_PROXY_CIDRS", "").split(",") if v.strip())
        if hops and not proxies:
            raise ValueError("API_PROXY_HOPS requires API_TRUSTED_PROXY_CIDRS")
        return cls(flag(env, "API_RATE_LIMIT_ENABLED", env.get("AUTH_MODE", "").strip().lower() == "firebase"),
            integer(env, "API_ACCOUNT_REQUESTS_PER_WINDOW", 20, 1, 10000),
            integer(env, "API_IP_REQUESTS_PER_WINDOW", 60, 1, 10000),
            integer(env, "API_RATE_WINDOW_SECONDS", 60, 1, 3600), hops, proxies)


def client_ip(request, settings):
    raw = request.client.host if request.client else "unknown"
    try:
        peer = ipaddress.ip_address(raw)
        if settings.proxy_hops and any(peer in network for network in settings.trusted_proxies):
            addresses = request.headers.get("x-forwarded-for", "").split(",")
            if len(addresses) >= settings.proxy_hops:
                peer = ipaddress.ip_address(addresses[-settings.proxy_hops].strip())
        # One IPv6 client cannot evade its limit by rotating interface addresses.
        return str(ipaddress.ip_network(f"{peer}/64", strict=False)) if peer.version == 6 else str(peer)
    except ValueError:
        return raw  # Malformed forwarded headers never choose a different identity.


def protected_work(request):
    path = request.url.path.rstrip("/")
    if path == "/api/v1/ready":
        return request.method == "GET"
    return request.method == "POST" and path.startswith("/api/v1/") and not path.endswith("/cancel")


class RequestLimiter:
    def __init__(self, documents, settings, *, clock=time):
        self.documents, self.settings, self.clock = documents, settings, clock

    def admit(self, account, ip):
        now = self.clock()
        window = int(now // self.settings.seconds)
        identities = [("account", account, self.settings.account), ("ip", ip, self.settings.ip)]
        keys = ["api_rate_" + hashlib.sha256(f"{kind}:{identity}".encode()).hexdigest() for kind, identity, _ in identities]
        retry = max(1, int((window + 1) * self.settings.seconds - now + 0.999))
        def change(values):
            writes = {}
            for key, (_, _, limit) in zip(keys, identities, strict=True):
                old = values[key] or {}
                count = old.get("count", 0) if old.get("window") == window else 0
                if count >= limit:
                    return {}, retry
                writes[key] = {"window": window, "count": count + 1,
                    "expires_at": (datetime.fromtimestamp(now, UTC) + timedelta(days=1)).isoformat().replace("+00:00", "Z")}
            return writes, None
        return self.documents.transact(keys, change)


def install_rate_limit(app, *, limiter=None, settings=None):
    settings = settings or (limiter.settings if limiter else RateSettings.from_env())
    if not settings.enabled:
        return
    lock = Lock()
    instance = limiter
    def get_limiter():
        nonlocal instance
        with lock:
            if instance is None:
                from .jobs.settings import DiscussionSettings
                storage = DiscussionSettings.from_env()
                documents = (FirestoreDocuments(storage.project_id, storage.database, storage.collection)
                    if storage.store == "firestore" else SQLiteDocuments(storage.sqlite_path))
                instance = RequestLimiter(documents, settings)
        return instance

    def check(request):
        claims = app.state.authenticator.check(request.headers.get("authorization"))
        if claims is None:
            return None
        return get_limiter().admit(claims["sub"], client_ip(request, settings))

    @app.middleware("http")
    async def limit(request, call_next):
        if protected_work(request):
            try:
                retry = await run_in_threadpool(check, request)
            except AuthError as exc:
                return JSONResponse(status_code=exc.status,
                    content={"error": {"code": exc.code, "message": exc.message}},
                    headers={"WWW-Authenticate": 'Bearer error="invalid_token"'} if exc.status == 401 else {})
            except StoreUnavailable:
                return JSONResponse(status_code=503, content={"error": {"code": "DEPENDENCY_UNAVAILABLE",
                    "message": "Request admission is temporarily unavailable. Retry shortly."}})
            if retry is not None:
                return JSONResponse(status_code=429, headers={"Retry-After": str(retry)},
                    content={"error": {"code": "RATE_LIMITED", "message": "Too many requests. Wait before starting more work."}})
        return await call_next(request)
