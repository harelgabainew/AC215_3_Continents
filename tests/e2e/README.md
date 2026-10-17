# Live HTTP end-to-end checks

`test_claim_to_verdict.py` exercises the running web proxy and real analysis API,
RAG and FRED. It is opt-in and needs the complete stack and a server-side FRED key:

```powershell
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/e2e
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

These are HTTP tests, not browser tests. Values may change with FRED revisions.
The [test guide](../README.md) also documents:

- `apps/web/tests/e2e/`: desktop/mobile Chromium workflows and visual regression,
  with intercepted API responses.
- `apps/web/tests/integration/` plus `tests/frontend_integration/`: one isolated
  browser-to-Nginx-to-FastAPI check using synthetic external sources.

Offline browser checks cannot establish live provider availability. Generated
agent arguments and synthesis remain future capabilities, outside this coverage.
