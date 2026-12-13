# Local stack smoke checks

Use `just up` followed by `just smoke` for the credential-free fixture path. This exercises recorded inputs. To run real provider checks, configure [live startup](../../infra/runbooks/startup.md), then use `just up-live` and `just smoke live`. Live checks can consume provider quota.

## Optional HTTP service suite

Run [the service checks](test_services_start.py) separately against the running local live stack.

```powershell
$env:ANTAGONIST_LIVE_TESTS = '1'
uv run --project services/api --locked python -m pytest -q tests/smoke
Remove-Item Env:ANTAGONIST_LIVE_TESTS
```

Without `ANTAGONIST_LIVE_TESTS=1` every test skips, with no network access at import
or collection. The file is `LIVE_ONLY` in `scripts/test_lanes.py`, so no offline lane
or CI job runs it. It checks web `/healthz` and the page, API `/api/v1/health` as
liveness only and `/api/v1/ready` separately (which runs a small live Jev/RAG/FRED
analysis), RAG `/ready` for the complete index, an optional ERE test that runs only
when `ANTAGONIST_ERE_URL` is set, and that responses contain no configured secret
values. Addresses default to the Compose host ports and can be overridden with
`ANTAGONIST_BASE_URL`, `ANTAGONIST_API_URL` and `ANTAGONIST_RAG_URL`. It sends no
Firebase or service authorization header, so it is for an unauthenticated local
stack. See [the live end-to-end guide](../e2e/README.md) for a request through the browser-facing proxy.

[Deployment checks](../README.md#post-deploy-smoke-checks) run against different services and identities. Verify saved jobs and authenticated access separately.
