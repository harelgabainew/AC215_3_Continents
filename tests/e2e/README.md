# Live HTTP end-to-end checks

`test_claim_to_verdict.py` exercises the running web proxy and real analysis API,
Jev, RAG and FRED. It is opt-in and needs the complete stack and server-side Jev/FRED keys:

```powershell
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/e2e
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

These are HTTP tests, not browser tests. Values may change with FRED revisions.
The default is `http://127.0.0.1:5175`; `ANTAGONIST_BASE_URL` overrides it,
but the helper sends no Firebase token. These commands are for an unauthenticated
local stack, not unchanged acceptance checks for the protected hosted service.
The [test guide](../README.md) also documents:

- `apps/web/tests/e2e/`: desktop/mobile Chromium workflows and visual regression,
  with intercepted API responses.
- `apps/web/tests/integration/` plus `tests/frontend_integration/`: isolated
  browser-to-Nginx-to-FastAPI checks using recorded Jev/FRED responses and controlled retrieval.

Offline browser checks cannot establish live provider availability. Generated
agent arguments and synthesis remain future capabilities, outside this coverage.
