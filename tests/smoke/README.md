# Local stack smoke checks

`test_services_start.py` is an executable, opt-in live check of the running local
Compose stack (it was a comment-only scaffold in earlier revisions). Start the stack,
then opt in:

```powershell
docker compose up --build -d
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
stack, not the hosted service. It is not a clean-checkout acceptance rehearsal:
starting containers with `make run` alone is not an acceptance result either.

Checks of the deployed dev services are separate: `scripts/post_deploy_smoke.py`, run
by the `smoke` jobs in the deploy workflows (see the
[post-deploy smoke section](../README.md#post-deploy-smoke-checks)).

The executable live checks are in [scripts](../../scripts/README.md), including
`smoke_test.py` and `smoke_arguments.py`. The [startup runbook](../../infra/runbooks/startup.md)
distinguishes process health, completed ingestion and full API readiness;
`just smoke` runs the existing live smoke script.

The [recovery runbook](../../infra/runbooks/restore.md) records the limits of the
dated index restore rehearsal. A new independent full-stack setup and a dedicated
secret-sentinel rehearsal are not established by this smoke test. Record actual
results when those checks are performed.
