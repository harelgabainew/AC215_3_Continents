# ERE diagnostic service

## Versioned multi-predictor v3

`POST /api/v3/relationships/analyze` accepts `{"target":"INDPRO","predictors":["PCE","RSAFS"]}`,
with at most three distinct explanatory series and a different target.
`GET /api/v3/ready` checks configuration only. V1 and v2 remain available unchanged.
Enable `ERE_MODEL_CONTEXT=true` on API and both workers, with a configured ERE URL
and FRED secret on ERE. This flag takes priority over `ERE_ON_DEMAND`.

V3 fetches fresh histories at one vintage, from 2000 through the latest complete
period. Native monthly/quarterly/annual inputs are aligned without gap filling.
At coarser frequencies, indexes, percentages/ratios and annualized rates use means;
other stocks use last and other flows sum. This explicit policy differs from v2.
ADF transforms, BIC lag selection and backward predictor selection retain full
receipts, variable units, aggregation and transformed-series labels.

The `ere-service-3.0` envelope contains `ere-model-fit-1`. Retention is selection
context. A long-run estimate is sum(predictor coefficients) divided by one minus
sum(target coefficients); unstable AR dynamics or denominator <= 1e-6 withhold
it. Its sign is not a correlation coefficient, causal proof, significance result
or forecast validation. No factual verdict changes on failure. Two concurrent
fits and bounded acquisition protect the service. See
[validation](../../docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md) and
[rollout](../../infra/runbooks/phase6-model-rollout.md). V3 is deployed; the
[release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md) records its
authenticated fit, missing-data refusal, revision and completed application checks.

**MS4 status, November 21:** Discussion Live reuses this frozen diagnostic after
eligible factual gates; two real-provider local discussion cases reached it.
No new MS4 temporal/predictive improvement has been trained, evaluated or promoted.
See [W5 and its remaining scientific work](../../docs/milestones/ms4/documents/STATUS_MS4.md).

The existing v1 service loads one hash-verified report produced by the
[offline ERE runner](../../ml/README.md#offline-ere-pilot), either locally or in
the Vertex AI bundle pipeline. It returns **in-sample
predictor-selection context** for monthly CPI growth → unemployment-rate level.
V1 does not fit models, fetch FRED/Jev data, forecast, assess causal effects or
change a factual verdict. The main application can attach compatible results
after factual gates; the frontend displays them as separate Statistical context.

The package serves a complete report bundle produced by
`antagonist_ml.ere.runner select`: `manifest.json`, `profile.json` and `report.json`.
The loader verifies hashes, profile/report consistency and interpretation limits.
The original raw histories need not be present in the serving container. They
remain required for reproducing the fitted report.

## On-demand v2

The standalone v2 endpoint runs the same ADF, lag-order BIC and backward
predictor-block selection as the notebook. It does not need the frozen bundle.
Without on-demand flags, the application uses the frozen v1 path. The full
[live startup profile](../../infra/runbooks/startup.md) enables v3 model context;
the API also retains v2 for eligible relationships and the default historical
window. The
[routing handoff](../../docs/team/ERE_ROUTING_HANDOFF.md) explains eligibility and
why factual claim dates do not bound the fit.

From the repository root, with `FRED_API_KEY` in the untracked root `.env`:

```powershell
uv run --project services/ere --locked --extra live --env-file .env python -m uvicorn antagonist_ere.main:app --host 127.0.0.1 --port 8003 --no-access-log
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8003/api/v2/relationships/analyze' -ContentType 'application/json' -Body '{"target":"UNRATE","predictor":"CPIAUCSL","start":"2000-01-01","end":"2025-09-30"}'
```

`GET /api/v2/ready` checks configuration, not live FRED connectivity. The POST
accepts catalog FRED IDs and optional `start` (default January 2000) and `end`
(default latest complete period). Every request fetches fresh observations at
one FRED vintage and refits on the available common history. The five monthly
pilot controls are candidates; a control used by the claim is not added twice.
The coarser claim series determines the monthly, quarterly or calendar-year
model frequency. Faster inputs are grouped by observation date: use the last
stock observation and sum flows, including flow indexes and annualized flows,
under this project's modeling rule. No upsampling or gap filling. A
daily-only/weekly-only or semiannual model calendar is not yet supported.
Requests may span up to 150 years; the existing minimum-history and regression
checks still apply.

The report identifies the input series, aggregation frequency, vintage, fitted
dates, transforms, lags and whether the explanatory series was retained.
Retention does not establish a causal effect. No forecasting, holdout, data
cache or fit cache is used. This endpoint has not been deployed to Cloud Run.

## Run locally

From the repository root, after producing or obtaining the exact frozen bundle:

```powershell
$env:ERE_ARTIFACT_DIR = (Resolve-Path artifacts/ere/martin-pilot-2026-11-06/selection).Path
uv run --project services/ere --locked python -m uvicorn antagonist_ere.main:app --host 127.0.0.1 --port 8003 --no-access-log
```

`ERE_ARTIFACT_DIR` is server configuration, never a request field. A missing or
invalid artifact leaves liveness available and readiness false. The service loads
the bundle once at process creation; restart it to validate and serve a new
immutable version. Mount the bundle read-only in containers. No provider
credentials are needed. The service is intended for an internal network or a
loopback listener. For Cloud Run, [pulumi/](pulumi/README.md) deploys it as a
private, IAM-only service invoked by the API runtime service account, together
with the [Vertex AI pipeline](vertexpipeline/README.md) that produces bundles in
Cloud Storage. A promoted pipeline run is mounted read-only (`bundleRun`); the
`cloudrun` Docker target instead copies a local bundle from the named build
context `ere-bundle` (`bundlePath`). The
[November 11 cloud record](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents the private service and successful snapshot → select → validate
pipeline run `4640159590015565824`. This is bundle production/serving evidence,
not a recorded cloud diagnostic request, held-out forecast validation or MiniLM
training. Successful pipeline
completion does not automatically promote a bundle; `bundleRun` selects it
separately.

For private Cloud Run invocation, the API sets `ERE_AUTH=google-id-token` and
`ERE_API_URL` to the HTTPS service origin. Its client obtains a metadata-server
ID token for that audience within the existing ERE deadline and forwards
`X-Request-ID`. Cloud Run IAM checks the token using the API runtime account's
invoker grant; the ERE application itself has no Firebase sign-in middleware.
Compose leaves this mode off and does not pass `ERE_AUTH`.

V1-only serving does not load the scientific stack. The container includes the
optional `live` extra; v2 is enabled by a configured `FRED_API_KEY`.

For the optional internal Compose service:

```powershell
# ERE_BUNDLE_PATH defaults to the stage 1 selection directory in .env.example.
docker compose --profile ere up -d --build ere
docker compose logs ere
```

`ERE_BUNDLE_PATH` selects the host bundle directory mounted read-only at
`/app/ere-bundle`. Compose sets `ERE_ARTIFACT_DIR` to that container path and uses
the `runtime` Docker target. The service listens at `http://ere:8003` inside the
Compose network; it publishes no host port. To connect the application, also set
`ERE_API_URL=http://ere:8003` in the root `.env` and recreate the API with
`docker compose --profile ere up --build -d api web ere`. A blank URL disables
attachment. Publishing the hosted frontend is a separate release operation.

## Verification

After a Cloud Run deployment, `node services/ere/e2e-local-tester.js` checks the
deployed API -> ERE hop from your machine. It confirms an unauthenticated call is
refused, takes an ID token as the API runtime service account (audience = ERE URL),
checks readiness, sends a matching analysis request and a year-over-year request
that must be refused, and finds the request's `X-Request-ID` as ERE's
`correlation_id` in Cloud Logging. It needs `gcloud`, the Pulumi stacks (or
`ERE_URL`/`API_SA`), and `roles/iam.serviceAccountTokenCreator` for your user on
the API runtime service account; it never changes IAM and prints the grant command
if impersonation is refused. It does not exercise the API's metadata-server token
path, which runs only inside Cloud Run.

The `tests` Docker target includes the lightweight service, artifact, contract
and API-client checks, including v2 fits with mocked FRED. It needs no provider credentials:

```powershell
docker build --target tests -f services/ere/Dockerfile -t antagonist-ere-service-tests .
docker run --rm --network none antagonist-ere-service-tests
```

With the loopback server above running, exercise actual HTTP readiness, matching
diagnostic retrieval and the intentional year-over-year refusal:

```powershell
uv run --project services/ere --locked python scripts/smoke_ere.py --url http://127.0.0.1:8003 --output artifacts/ere/service-smoke-new.json
```

Use a new output filename; receipts cannot overwrite an earlier run. This smoke
uses the loaded frozen report, not FRED/Jev or the application's factual gate.
See the [stage 2 record](../../docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
for executed checks and their actual limits rather than treating these commands
as evidence of a completed run.

## Endpoints

| Endpoint | Behavior |
|---|---|
| `GET /api/v1/health` | Process liveness, without dependency calls |
| `GET /api/v1/ready` | 200 with loaded profile/run/report identity; 503 without a validated artifact |
| `GET /api/v1/capabilities` | Actual loaded profile, target/predictor definitions and fitted sample coverage; explicitly no forecasts or causal identification |
| `POST /api/v1/relationships/analyze` | Typed frozen diagnostic response or explicit unsupported/unavailable result |
| `GET /docs`, `GET /openapi.json` | Generated service contract documentation |

Example request for a matching profile (this alone does not establish that its
historical factual prerequisites passed):

```json
{
  "schema_version": "ere-service-1.0",
  "operation": "predictor_selection",
  "analysis_id": "example-analysis",
  "link_id": "L1",
  "premise_statement_id": "C1",
  "conclusion_statement_id": "C2",
  "profile_id": "martin-monthly-cpi-unrate-diagnostic-v1",
  "target": {"series_id": "UNRATE", "transform": "level"},
  "predictor": {"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"},
  "claim_window": {"start": "2020-01-01", "end": "2021-01-01"}
}
```

All period boundaries use month-start dates. The claim window must lie inside
the fitted report sample. The response still describes the **full fitted sample**,
not a newly fitted analysis or causal test of the requested subperiod. It echoes
the analysis/link/statement IDs and profile, and includes the loaded result's run,
snapshot and report hashes, transforms, controls, BIC selection history and limits.
Numeric estimates are finite decimal strings; they are not exact observations.

`completed` means report retrieval completed. `context_only: true`,
`evaluation_mode: in_sample`, `causal_status: not_established`,
`direction_status: not_assessed` and `uncertainty_status: not_evaluated` remain
explicit. The original pilot removed CPI; that must never be presented as a false
inflation claim or proof against a causal effect.

Unknown profiles return `unsupported/profile_not_available`. Swapped direction,
different series or a year-over-year inflation definition return
`unsupported/metric_mismatch`. Unsupported windows return
`unsupported/period_out_of_scope`. These are HTTP 200 typed outcomes. Missing or
invalid bundles return HTTP 503 with `unavailable`; malformed requests return a
sanitized 422. POST bodies are bounded to 32 KiB and a ten-second acquisition
window. Responses disable caching.

Logs are JSON lines on stderr from `src/antagonist_ere/logger.py`, a copy of the
API and RAG loggers. Each line carries `service: "ere"`, `severity` (read by Cloud
Logging; `levelname` is kept) and, during a request, `correlation_id`. A safe
incoming `X-Request-ID` (1-64 of `A-Za-z0-9._-`) becomes the correlation ID and is
echoed; otherwise the server generates one. The API client forwards its own request
ID, so one diagnostic request spans both services, for example
`jsonPayload.correlation_id="<id>"` with `resource.labels.service_name` matching
the API or ERE service. Events are `request_completed` per request (probes at
DEBUG), `ere_bundle_loaded` (profile, run, report hash) or `ere_bundle_unavailable`
(code only) at startup, `ere_analysis_completed` (analysis/link/profile IDs, status,
code) and `ere_request_invalid` (error count). Logs never contain raw bodies, query
strings, caller headers, credentials or artifact paths.

## Integration boundary

The upstream application must check factual prerequisites before making this
request. A caller-supplied statement ID is correlation metadata, not evidence of
a supported factual claim. The service cannot independently establish that gate.
The current app commonly uses year-over-year CPI, which intentionally does not
match this monthly-growth profile. Serving this report does not broaden those
grounding semantics. The application now attaches compatible results to passed
factual gates and displays them separately as Statistical context.

`services/api/src/antagonist_api/ere_client.py` supplies a validated service
client used by `orchestration/ere_adapter.py`. All relationships share a ten-second
stage budget bounded by the remaining analysis deadline, with cancellation and
response validation. Set `ERE_API_URL=http://ere:8003` on the API and start the
`ere` Compose profile to enable it. A blank URL leaves ERE unavailable while
factual checks continue. `AnalysisResponse` and the frontend now use 0.10.0;
the standalone service contract remains `ere-service-1.0`.

See the [integration plan](../../docs/milestones/ms3/ERE_INTEGRATION_PLAN.md) and
[stage 1 reproduction record](../../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md).
Offline contract/service tests and live HTTP checks have separate evidence; a
working report endpoint is not held-out model validation, trained-reranker cloud
inference or completion of all MS3 training requirements. The November 11 record
above provides the separate cloud deployment/pipeline evidence.
