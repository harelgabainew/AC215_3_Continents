# ERE stage 2: internal frozen-report service

**Implemented locally · November 6, 2026.** Harel requested continuing after the
[offline foundation](../ere-stage1-2026-11-06/README.md). The service now exposes
that exact verified report through a standalone typed API. It does not yet run
inside the user-facing argument pipeline or render an ERE result in the frontend.
No shared-site publication or cloud deployment occurred in this stage.

## What runs

`services/ere` has its own locked environment and Docker image. The `ere` Compose
profile starts an internal service on port 8003 with a read-only report bundle,
no host port, a non-root runtime user and no FRED/Jev credentials. Scientific
training packages are absent from the serving runtime. Startup loads and validates
the bundle; readiness reports that outcome. Requests never train, fetch observations
or rewrite the bundle.

The service verifies the bundle's run identity, file hashes, fixed profile,
monthly transforms, sample calendar, lag/BIC selection history and coefficients.
Missing or corrupt artifacts leave liveness available but readiness false.
Replacing a mounted artifact requires restart/revalidation; requests use the
already loaded immutable report. A valid hash proves identity, not causal validity
or scientific release approval. The profile remains explicitly experimental.

Endpoints:

- `GET /api/v1/health`, `/api/v1/ready` and `/api/v1/capabilities`.
- `POST /api/v1/relationships/analyze` returns an `ERERequest`/`EREResponse`
  diagnostic outcome, with `context_only: true` and `evaluation_mode: in_sample`.
- `/docs` and `/openapi.json` describe the standalone service schema.

A matching monthly CPI-growth → unemployment-level request returns the original
selection report. Year-over-year inflation, reversed direction, unknown profiles
and unsupported periods produce typed unsupported results. No result states
whether a submitted causal claim is true. The submitted window selects applicable
context within the report's sample; it does not refit a model for that subperiod.

## Interface prepared for application integration

Shared definitions live in `packages/contracts/src/antagonist_contracts/ere.py`;
`ere_request.json` and `ere_response.json` are exported from those definitions.
The current `AnalysisResponse` remains **0.9.0**, with unchanged exported browser
schemas and generated frontend types. Nothing silently enables ERE in Jev or
the application orchestrator.

`services/api/src/antagonist_api/ere_client.py` supplies synchronous `analyze`
and asynchronous `analyze_async` boundaries, typed unavailable/error results,
response-size limits, identity/metric/window checks, no redirects, a total timeout
of at most ten seconds and cancellation of pending I/O. It logs outcome codes,
correlation IDs and duration without provider URLs or payloads. The asynchronous
path prevents a stalled read from bypassing the total budget; the sync wrapper
must not be called from an active event loop.

The client is deliberately not called by `ArgumentPipeline` yet. Application
integration must first map exact grounded metrics and passed factual gates into
these requests. The report service cannot prove that caller-supplied claim IDs
passed verification. Monthly growth must not substitute for the app's common
year-over-year inflation interpretation.

## Validation evidence

The [real HTTP receipt](http-smoke.json) records a request to the running Compose
service, its capabilities/readiness, completed monthly diagnostic and typed YoY
refusal. It uses the stage 1 run
`337269060e00f6b9d79b3cd062d17d891c9c10a59d1d851e931ee99bbd5ae22e` and report SHA256
`5757538a943fbee1b554a6aaa731d3f5ab4bbe0503bdcc1f8dd249d1cb1fc676`.
Actual UTC receipt timestamps are preserved, separately from the session date.
The container was healthy; runtime inspection confirmed no scientific packages
or provider credentials. This HTTP check does not exercise factual gating or UI.
The finalized application `EREClient` also called the running service from a
separate container on `the-antagonist_default`, validated the completed response
and recovered the same run identity. No MockTransport was used for that check.

The prior Docker-engine blocker is resolved. The stage 1 scientific Docker image
built successfully and **43 tests passed with networking disabled**. Stage 2
contract/client/service checks cover malformed bundles, metric and window
mismatches, request/response bounds, immutable loading, safe logs, missing artifacts,
stalled-read timeout/cancellation and the client-to-service contract.
**67 checks passed in the final network-disabled service test container.**
**96 checks passed in the API environment**, covering the new client/schemas
alongside existing contracts and argument-pipeline behavior. These totals overlap
in shared tests and should not be added as unique-test counts. The existing
Starlette/httpx TestClient deprecation warning remains; no test failed.

## Run and reproduce

See [service setup and request examples](../../../../../services/ere/README.md).
The optional profile does not start or alter the existing API/web services:

```powershell
docker compose --profile ere up -d --build ere
docker compose exec ere python -c "import json,urllib.request; print(json.load(urllib.request.urlopen('http://127.0.0.1:8003/api/v1/ready')))"
docker build --target tests -f services/ere/Dockerfile -t antagonist-ere-service-tests .
docker run --rm --network none antagonist-ere-service-tests
```

`scripts/smoke_ere.py --url <service-origin> --output <new-receipt.json>` performs
the real HTTP check without FRED or Jev. Use the service's locked environment and
an origin reachable from that process; Compose does not expose a host port.
For the verified internal smoke, the script was sent over stdin to
`docker compose exec -T ere python - --url http://127.0.0.1:8003 --output /tmp/ere-stage2-http.json`.
Copy the script through stdin or run it from a client container on the Compose
network. The ordinary application API still has no ERE route activation.

## Next boundary

Stage 3 will connect factual gates → metric/profile adapter → this client → a
coordinated application response/UI update. A matching year-over-year report or
an explicitly supported monthly interpretation is needed for user-facing examples.
Do not weaken grounding or choose the first ambiguous series merely to trigger
the diagnostic. The ordinary default argument has a failed factual premise and
must continue to block ERE for its link.

Held-out full/reduced evaluation, forecast uncertainty and a prediction API remain
later scientific work. Pam's cloud handoff still requires authenticated deployment,
artifact availability, tracked training/workflow, monitoring and restore evidence;
this local report API does not complete those MS3 requirements.
