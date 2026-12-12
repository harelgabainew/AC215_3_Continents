# The smoke-check script itself, against a local fake server.
"""Offline tests for scripts/post_deploy_smoke.py using a local HTTP server."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from scripts import post_deploy_smoke as smoke

TOKEN = "RAGTOKEN-s3cr3t-9f8e7d"
ERE_TOKEN = "ERETOKEN-t0p-s3cr3t-1a2b"
HTML = {"Content-Type": "text/html; charset=utf-8"}


class Server:
    """Local server; routes map (method, path[, auth kind]) to a reply list.

    A reply is (status, headers, body). Replies are consumed in order and the
    last one repeats, so [503, 503, 200] tests retries. Auth kind is "token"
    for a known test token, "none" for no header and "other" for anything else.
    """

    def __init__(self):
        self.routes = {}
        self.requests = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_any(self):
                auth = self.headers.get("Authorization")
                kind = "none" if auth is None else "token" if auth in (f"Bearer {TOKEN}", f"Bearer {ERE_TOKEN}") else "other"
                server.requests.append((self.command, self.path, dict(self.headers)))
                replies = server.routes.get((self.command, self.path, kind)) or server.routes.get(
                    (self.command, self.path), [(404, {}, "not found")]
                )
                status, headers, body = replies.pop(0) if len(replies) > 1 else replies[0]
                data = body.encode()
                self.send_response(status)
                for name, value in headers.items():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)

            do_GET = do_OPTIONS = handle_any

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}"
        threading.Thread(target=self.httpd.serve_forever, args=(0.01,), daemon=True).start()

    def route(self, method, path, *replies, auth=None):
        key = (method, path, auth) if auth else (method, path)
        self.routes[key] = list(replies)

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def good_config(api_url):
    return {"apiBaseUrl": api_url, "firebase": {"projectId": "proj", "authDomain": "proj.firebaseapp.com"}}


@pytest.fixture
def servers():
    """Returns (main, ere): main serves web, api and rag paths; ere serves the ERE path."""
    main, ere = Server(), Server()
    main.route("GET", "/", (200, HTML, "<html></html>"))
    main.route("GET", "/app-config.json", (200, {}, json.dumps(good_config(main.url))))
    main.route("GET", "/api/v1/health", (200, {}, "ok"))
    main.route("GET", "/api/v1/examples", (401, {}, "nope"))
    main.route(
        "OPTIONS",
        "/api/v1/examples",
        (204, {"Access-Control-Allow-Origin": main.url, "Access-Control-Allow-Headers": "Authorization, Content-Type"}, ""),
    )
    main.route("GET", "/ready", (200, {}, "ready"), auth="token")
    main.route("GET", "/ready", (401, {}, "unauthorized"), auth="none")
    ere.route("GET", "/api/v1/health", (200, {}, "ok"), auth="token")
    ere.route("GET", "/api/v1/health", (403, {}, "forbidden"), auth="none")
    yield main, ere
    main.close()
    ere.close()


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("WEB_URL", "WEB_API_URL", "API_URL", "RAG_URL", "ERE_URL", "SMOKE_TIMEOUT", "RAG_ID_TOKEN", "ERE_ID_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("RAG_ID_TOKEN", TOKEN)
    monkeypatch.setenv("ERE_ID_TOKEN", ERE_TOKEN)


@pytest.fixture(autouse=True)
def fake_time(monkeypatch):
    """Sleeping advances a fake clock so retries and deadlines run instantly."""
    now = [0.0]
    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(smoke, "sleep", fake_sleep)
    monkeypatch.setattr(smoke, "clock", lambda: now[0])
    return sleeps


def run(capsys, *argv):
    code = smoke.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def all_args(main, ere, check="web,api,rag,ere"):
    return ["--check", check, "--web-url", main.url, "--api-url", main.url, "--rag-url", main.url, "--ere-url", ere.url]


def test_all_checks_pass(servers, capsys):
    code, out = run(capsys, *all_args(*servers))
    assert code == 0, out
    assert "FAIL" not in out
    assert out.count("PASS web:") == 2
    assert out.count("PASS api:") == 4
    assert out.count("PASS rag:") == 2
    assert out.count("PASS ere:") == 2
    assert "SUMMARY: 10 passed, 0 failed, 0 skipped" in out


def test_urls_and_timeout_fall_back_to_env(servers, capsys, monkeypatch):
    main, ere = servers
    monkeypatch.setenv("WEB_URL", main.url + "/")
    monkeypatch.setenv("API_URL", main.url)
    monkeypatch.setenv("RAG_URL", main.url)
    monkeypatch.setenv("ERE_URL", "")  # empty string counts as absent
    monkeypatch.setenv("SMOKE_TIMEOUT", "5")
    code, out = run(capsys, "--check", "web,api,rag,ere")
    assert code == 0, out
    assert "SKIP ere: no ERE url given" in out


def test_web_api_base_url_mismatch_fails(servers, capsys):
    main, ere = servers
    main.route("GET", "/app-config.json", (200, {}, json.dumps(good_config("https://other.example"))))
    code, out = run(capsys, *all_args(main, ere, "web"))
    assert code == 1
    assert "FAIL web: GET /app-config.json" in out
    assert "apiBaseUrl" in out


@pytest.mark.parametrize("source", ["argument", "environment"])
def test_web_cutover_keeps_cloud_run_api_checks(servers, capsys, monkeypatch, source):
    main, ere = servers
    gke = "https://gke.example"
    main.route("GET", "/app-config.json", (200, {}, json.dumps(good_config(gke))))
    args = all_args(main, ere, "web,api")
    if source == "argument":
        args += ["--web-api-url", gke + "/"]
    else:
        monkeypatch.setenv("WEB_API_URL", gke + "/")
    code, out = run(capsys, *args)
    assert code == 0, out
    assert "SUMMARY: 6 passed, 0 failed, 0 skipped" in out
    assert any(path == "/api/v1/health" for _, path, _ in main.requests)


def test_web_cutover_still_rejects_wrong_config(servers, capsys):
    main, ere = servers
    code, out = run(capsys, *all_args(main, ere, "web,api"), "--web-api-url", "https://gke.example")
    assert code == 1
    assert "FAIL web: GET /app-config.json" in out
    assert out.count("PASS api:") == 4


def test_web_trailing_slash_is_normalized(servers, capsys):
    main, ere = servers
    main.route("GET", "/app-config.json", (200, {}, json.dumps(good_config("https://x.example/"))))
    code, out = run(capsys, "--check", "web", "--web-url", main.url + "/", "--api-url", "https://x.example")
    assert code == 0, out
    assert "PASS web: GET /app-config.json" in out


def test_web_missing_firebase_project_id_fails(servers, capsys):
    main, ere = servers
    config = good_config(main.url)
    del config["firebase"]["projectId"]
    main.route("GET", "/app-config.json", (200, {}, json.dumps(config)))
    code, out = run(capsys, *all_args(main, ere, "web"))
    assert code == 1
    assert "firebase.projectId" in out


def test_web_non_json_app_config_fails(servers, capsys):
    main, ere = servers
    main.route("GET", "/app-config.json", (200, HTML, "<html>spa fallback</html>"))
    code, out = run(capsys, *all_args(main, ere, "web"))
    assert code == 1
    assert "not valid JSON" in out


def test_web_root_must_be_html(servers, capsys):
    main, ere = servers
    main.route("GET", "/", (200, {"Content-Type": "application/json"}, "{}"))
    code, out = run(capsys, *all_args(main, ere, "web"))
    assert code == 1
    assert "FAIL web: GET / serves HTML" in out


def test_web_check_needs_both_urls(capsys):
    code, out = run(capsys, "--check", "web", "--web-url", "http://127.0.0.1:9")
    assert code == 1
    assert "FAIL web:" in out


def test_api_examples_without_token_returning_200_fails(servers, capsys):
    main, ere = servers
    main.route("GET", "/api/v1/examples", (200, {}, "[]"), auth="none")
    code, out = run(capsys, *all_args(main, ere, "api"))
    assert code == 1
    assert "FAIL api: GET /api/v1/examples without token is rejected" in out
    assert "PASS api: GET /api/v1/examples with invalid token is rejected" in out


def test_api_invalid_token_is_sent_and_rejected(servers, capsys):
    main, ere = servers
    run(capsys, *all_args(main, ere, "api"))
    sent = [h.get("Authorization") for m, p, h in main.requests if p == "/api/v1/examples" and m == "GET"]
    assert f"Bearer {smoke.INVALID_TOKEN}" in sent


def test_api_cors_preflight_sends_expected_headers(servers, capsys):
    main, ere = servers
    code, out = run(capsys, *all_args(main, ere, "api"))
    assert code == 0, out
    (_, _, headers), = [r for r in main.requests if r[0] == "OPTIONS"]
    assert headers["Origin"] == main.url
    assert headers["Access-Control-Request-Method"] == "GET"
    assert headers["Access-Control-Request-Headers"] == "authorization"


def test_api_cors_missing_authorization_header_fails(servers, capsys):
    main, ere = servers
    main.route(
        "OPTIONS",
        "/api/v1/examples",
        (204, {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Content-Type"}, ""),
    )
    code, out = run(capsys, *all_args(main, ere, "api"))
    assert code == 1
    assert "FAIL api: CORS preflight" in out


def test_api_cors_wildcard_headers_pass(servers, capsys):
    main, ere = servers
    main.route("OPTIONS", "/api/v1/examples", (200, {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}, ""))
    code, out = run(capsys, *all_args(main, ere, "api"))
    assert code == 0, out


def test_api_cors_skipped_without_web_url(servers, capsys):
    main, ere = servers
    code, out = run(capsys, "--check", "api", "--api-url", main.url)
    assert code == 0, out
    assert "SKIP api: CORS preflight" in out
    assert not [r for r in main.requests if r[0] == "OPTIONS"]


def test_rag_retries_503_then_passes(servers, capsys, fake_time):
    main, ere = servers
    main.route("GET", "/ready", (503, {}, "warming"), (503, {}, "warming"), (200, {}, "ready"), auth="token")
    code, out = run(capsys, *all_args(main, ere, "rag"))
    assert code == 0, out
    assert fake_time == [2.0, 4.0]  # exponential backoff
    assert "PASS rag: GET /ready with id token (status 200)" in out


def test_rag_retry_gives_up_at_deadline(servers, capsys, fake_time):
    main, ere = servers
    main.route("GET", "/ready", (503, {}, "warming"), auth="token")
    code, out = run(capsys, *all_args(main, ere, "rag"), "--timeout", "10")
    assert code == 1
    assert "FAIL rag: GET /ready with id token (status 503, expected 200" in out
    assert sum(fake_time) < 10  # never sleeps past the deadline


def test_non_transient_status_is_not_retried(servers, capsys, fake_time):
    main, ere = servers
    main.route("GET", "/ready", (403, {}, "denied"), auth="token")
    code, out = run(capsys, *all_args(main, ere, "rag"))
    assert code == 1
    assert fake_time == []


def test_connection_error_is_retried_then_fails(capsys, fake_time):
    code, out = run(capsys, "--check", "api", "--api-url", "http://127.0.0.1:1", "--timeout", "5")
    assert code == 1
    assert "FAIL api: GET /api/v1/health" in out
    assert fake_time  # retried at least once


def test_rag_unauthenticated_200_fails_as_not_private(servers, capsys):
    main, ere = servers
    main.route("GET", "/ready", (200, {}, "ready"), auth="none")
    code, out = run(capsys, *all_args(main, ere, "rag"))
    assert code == 1
    assert "FAIL rag: GET /ready without token is rejected" in out


def test_missing_rag_token_fails_without_requests(servers, capsys, monkeypatch):
    main, ere = servers
    monkeypatch.delenv("RAG_ID_TOKEN")
    code, out = run(capsys, *all_args(main, ere, "rag"))
    assert code == 1
    assert "FAIL rag: RAG_ID_TOKEN is not set" in out
    assert not main.requests


def test_rag_missing_url_fails(capsys):
    code, out = run(capsys, "--check", "rag")
    assert code == 1
    assert "FAIL rag:" in out


def test_ere_skipped_without_url(servers, capsys):
    main, ere = servers
    code, out = run(capsys, "--check", "ere")
    assert code == 0
    assert "SKIP ere: no ERE url given" in out


def test_ere_missing_token_fails(servers, capsys, monkeypatch):
    main, ere = servers
    monkeypatch.delenv("ERE_ID_TOKEN")
    code, out = run(capsys, *all_args(main, ere, "ere"))
    assert code == 1
    assert "FAIL ere: ERE_ID_TOKEN is not set" in out


def test_ere_unauthenticated_200_fails(servers, capsys):
    main, ere = servers
    ere.route("GET", "/api/v1/health", (200, {}, "ok"), auth="none")
    code, out = run(capsys, *all_args(main, ere, "ere"))
    assert code == 1
    assert "FAIL ere: GET /api/v1/health without token is rejected" in out


def test_tokens_never_printed_even_on_failure_paths(servers, capsys):
    main, ere = servers
    # Failure bodies that echo the tokens back, as a misbehaving service might.
    main.route("GET", "/ready", (403, {}, f"bad Bearer {TOKEN}"), auth="token")
    ere.route("GET", "/api/v1/health", (500, {}, f"boom {ERE_TOKEN}"), auth="token")
    code, out = run(capsys, *all_args(main, ere, "rag,ere"), "--timeout", "5")
    assert code == 1
    assert "FAIL rag:" in out and "FAIL ere:" in out
    assert TOKEN not in out and ERE_TOKEN not in out
    assert "Authorization" not in out
    assert "***" in out


def test_tokens_never_printed_on_success(servers, capsys):
    code, out = run(capsys, *all_args(*servers))
    assert code == 0
    assert TOKEN not in out and ERE_TOKEN not in out


def test_unknown_check_name_is_rejected(capsys):
    with pytest.raises(SystemExit) as exc:
        smoke.main(["--check", "web,bogus"])
    assert exc.value.code == 2
    assert "bogus" in capsys.readouterr().err


def test_exit_code_is_non_zero_when_any_check_fails(servers, capsys):
    main, ere = servers
    main.route("GET", "/api/v1/health", (500, {}, "down"))
    code, out = run(capsys, *all_args(main, ere, "api"), "--timeout", "3")
    assert code == 1
    assert "FAIL api: GET /api/v1/health" in out
    assert "PASS api: GET /api/v1/examples without token is rejected" in out
