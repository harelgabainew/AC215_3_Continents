"""Post-deploy smoke checks for the web app, API, RAG and ERE services.

Run by GitHub Actions after a Pulumi deploy. Standard library only; never calls
gcloud or any subprocess. ID tokens come from RAG_ID_TOKEN / ERE_ID_TOKEN only
and are redacted from every line printed.

    python scripts/post_deploy_smoke.py --check web,api,rag,ere \
        [--web-url URL] [--api-url URL] [--rag-url URL] [--ere-url URL] [--timeout S]

URLs fall back to WEB_URL, API_URL, RAG_URL, ERE_URL and the timeout to
SMOKE_TIMEOUT. Exit code is 0 unless a sub-check printed FAIL.
WEB_API_URL (or --web-api-url) sets the backend expected in the website config
when it differs from the API service being probed, such as a GKE cutover.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

CHECKS = ("web", "api", "rag", "ere")
INVALID_TOKEN = "not-a-real-token"  # deliberately bogus; must be rejected with 401
DEFAULT_TIMEOUT = 300.0  # seconds allowed per sub-check, including retries
REQUEST_TIMEOUT = 30.0  # seconds per individual HTTP request
FIRST_DELAY, MAX_DELAY = 2.0, 20.0  # exponential backoff between retries
MAX_BODY = 1_000_000

# Module-level so tests can make retries instant.
sleep = time.sleep
clock = time.monotonic


@dataclass
class Response:
    status: int  # 0 when no HTTP response arrived
    headers: dict[str, str] = field(default_factory=dict)  # lower-cased names
    body: str = ""
    error: str = ""


class _NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never forward an Authorization header."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if req.has_header("Authorization"):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(method: str, url: str, headers: dict[str, str] | None, timeout: float) -> Response:
    """One HTTP request. HTTP errors are responses; network errors set `error`."""
    request = urllib.request.Request(url, method=method, headers=headers or {})
    opener = urllib.request.build_opener(_NoAuthRedirect)
    try:
        with opener.open(request, timeout=timeout) as resp:
            return _response(resp.status, resp.headers, resp)
    except urllib.error.HTTPError as exc:
        return _response(exc.code, exc.headers, exc)
    except (urllib.error.URLError, OSError) as exc:  # TimeoutError is an OSError
        reason = getattr(exc, "reason", exc)
        return Response(0, error=f"{type(exc).__name__}: {reason}")


def _response(status, headers, stream) -> Response:
    body = stream.read(MAX_BODY).decode("utf-8", errors="replace")
    return Response(status, {k.lower(): v for k, v in headers.items()}, body)


def is_transient(resp: Response) -> bool:
    return resp.status in (0, 429) or resp.status >= 500


def normalize(url: str) -> str:
    return url.strip().rstrip("/")


class Smoke:
    def __init__(self, timeout: float, secrets: list[str]):
        self.timeout = timeout
        self.secrets = [s for s in secrets if s]
        self.counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}

    def emit(self, kind: str, check: str, text: str) -> None:
        for secret in self.secrets:
            text = text.replace(secret, "***")
        self.counts[kind] += 1
        print(f"{kind} {check}: {text}", flush=True)

    def request(self, method, url, headers=None) -> Response:
        """Retry transient failures with backoff until the sub-check deadline."""
        deadline = clock() + self.timeout
        delay = FIRST_DELAY
        while True:
            resp = fetch(method, url, headers, min(REQUEST_TIMEOUT, max(1.0, deadline - clock())))
            if not is_transient(resp) or clock() + delay >= deadline:
                return resp
            sleep(delay)
            delay = min(delay * 2, MAX_DELAY)

    def probe(self, check, what, method, url, statuses, headers=None,
              validate: Callable[[Response], str | None] | None = None) -> bool:
        """Request once (with retries), then report PASS or FAIL for `what`."""
        resp = self.request(method, url, headers)
        if resp.error:
            reason = resp.error
        elif resp.status not in statuses:
            wanted = "/".join(str(s) for s in statuses)
            reason = f"status {resp.status}, expected {wanted}"
            snippet = " ".join(resp.body.split())[:100]
            if snippet:
                reason += f"; body: {snippet}"
        else:
            reason = validate(resp) if validate else None
        if reason:
            self.emit("FAIL", check, f"{what} ({reason})")
            return False
        self.emit("PASS", check, f"{what} (status {resp.status})")
        return True


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def check_web(smoke: Smoke, web: str, api: str) -> None:
    if not web or not api:
        smoke.emit("FAIL", "web", "needs both web url and api url (--web-url/WEB_URL, --api-url/API_URL)")
        return

    def is_html(resp):
        ctype = resp.headers.get("content-type", "")
        return None if "text/html" in ctype.lower() else f"content-type {ctype!r}, expected text/html"

    def valid_config(resp):
        try:
            config = json.loads(resp.body)
        except ValueError:
            return "body is not valid JSON"
        if not isinstance(config, dict):
            return "body is not a JSON object"
        base = config.get("apiBaseUrl")
        if not isinstance(base, str) or normalize(base) != api:
            return f"apiBaseUrl {base!r} does not match api url {api}"
        firebase = config.get("firebase")
        firebase = firebase if isinstance(firebase, dict) else {}
        for key in ("projectId", "authDomain"):
            value = firebase.get(key)
            if not isinstance(value, str) or not value.strip():
                return f"firebase.{key} missing or empty"
        return None

    smoke.probe("web", "GET / serves HTML", "GET", f"{web}/", (200,), validate=is_html)
    smoke.probe("web", "GET /app-config.json matches api url", "GET",
                f"{web}/app-config.json", (200,), validate=valid_config)


def check_api(smoke: Smoke, api: str, web: str) -> None:
    if not api:
        smoke.emit("FAIL", "api", "needs api url (--api-url/API_URL)")
        return
    examples = f"{api}/api/v1/examples"
    smoke.probe("api", "GET /api/v1/health", "GET", f"{api}/api/v1/health", (200,))
    smoke.probe("api", "GET /api/v1/examples without token is rejected", "GET", examples, (401,))
    smoke.probe("api", "GET /api/v1/examples with invalid token is rejected", "GET", examples,
                (401,), headers=bearer(INVALID_TOKEN))
    if not web:
        smoke.emit("SKIP", "api", "CORS preflight needs a web url (it is the Origin)")
        return

    def cors_ok(resp):
        allow_origin = resp.headers.get("access-control-allow-origin", "")
        allow_headers = resp.headers.get("access-control-allow-headers", "")
        if allow_origin not in ("*", web):
            return f"Access-Control-Allow-Origin {allow_origin!r}, expected {web!r} or '*'"
        if allow_headers.strip() != "*" and "authorization" not in allow_headers.lower():
            return f"Access-Control-Allow-Headers {allow_headers!r} lacks authorization"
        return None

    preflight = {"Origin": web, "Access-Control-Request-Method": "GET",
                 "Access-Control-Request-Headers": "authorization"}
    smoke.probe("api", "CORS preflight allows web origin", "OPTIONS", examples, (200, 204),
                headers=preflight, validate=cors_ok)


def check_private_service(smoke: Smoke, check: str, url: str, path: str, token: str, token_env: str) -> None:
    """Authenticated GET must be 200; the same GET without a token must be 401/403."""
    if not token:
        smoke.emit("FAIL", check, f"{token_env} is not set")
        return
    smoke.probe(check, f"GET {path} with id token", "GET", f"{url}{path}", (200,), headers=bearer(token))
    smoke.probe(check, f"GET {path} without token is rejected", "GET", f"{url}{path}", (401, 403))


def build_parser() -> argparse.ArgumentParser:
    def check_list(value: str) -> list[str]:
        names = [n.strip() for n in value.split(",") if n.strip()]
        unknown = [n for n in names if n not in CHECKS]
        if unknown or not names:
            raise argparse.ArgumentTypeError(f"unknown check(s) {unknown or value!r}; choose from {', '.join(CHECKS)}")
        return names

    parser = argparse.ArgumentParser(description="Post-deploy smoke checks.")
    parser.add_argument("--check", required=True, type=check_list, help="comma-separated: " + ",".join(CHECKS))
    for name in CHECKS:
        parser.add_argument(f"--{name}-url", help=f"or {name.upper()}_URL")
    parser.add_argument("--web-api-url", help="expected website backend (or WEB_API_URL; defaults to API_URL)")
    parser.add_argument("--timeout", type=float, help="seconds per sub-check incl. retries (or SMOKE_TIMEOUT; default 300)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    urls = {n: normalize(getattr(args, f"{n}_url") or os.environ.get(f"{n.upper()}_URL") or "") for n in CHECKS}
    web_api = normalize(args.web_api_url or os.environ.get("WEB_API_URL") or urls["api"])
    try:
        timeout = args.timeout or float(os.environ.get("SMOKE_TIMEOUT") or DEFAULT_TIMEOUT)
    except ValueError:
        parser.error("SMOKE_TIMEOUT must be a number")
    rag_token = os.environ.get("RAG_ID_TOKEN", "")
    ere_token = os.environ.get("ERE_ID_TOKEN", "")
    smoke = Smoke(timeout, [rag_token, ere_token])

    runners = {
        "web": lambda: check_web(smoke, urls["web"], web_api),
        "api": lambda: check_api(smoke, urls["api"], urls["web"]),
        "rag": lambda: (
            check_private_service(smoke, "rag", urls["rag"], "/ready", rag_token, "RAG_ID_TOKEN")
            if urls["rag"] else smoke.emit("FAIL", "rag", "needs rag url (--rag-url/RAG_URL)")),
        "ere": lambda: (
            check_private_service(smoke, "ere", urls["ere"], "/api/v1/health", ere_token, "ERE_ID_TOKEN")
            if urls["ere"] else smoke.emit("SKIP", "ere", "no ERE url given")),
    }
    for name in dict.fromkeys(args.check):
        try:
            runners[name]()
        except Exception as exc:  # keep going; a crash is a FAIL, never a traceback with secrets
            smoke.emit("FAIL", name, f"unexpected {type(exc).__name__}")

    c = smoke.counts
    print(f"SUMMARY: {c['PASS']} passed, {c['FAIL']} failed, {c['SKIP']} skipped", flush=True)
    return 1 if c["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
