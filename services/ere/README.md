# ERE on-demand service

The service fits **in-sample predictor selection** for one FRED target and one to
three explanatory series on demand. It does not forecast, assess causal effects or
change a factual verdict. The application calls it after a passed factual gate and
the frontend shows the result separately as Statistical context.

**History:** the frozen-report service (v1), its offline snapshot/select runner and
the Vertex AI bundle pipeline were removed on November 30, 2026. Their executed
checks remain in the [stage 1](../../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md),
[stage 2](../../docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md),
[stage 3](../../docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) and
[November 11 cloud](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records.

## What a request does

`POST /api/v2/relationships/analyze` accepts catalog FRED IDs and optional `start`
(default January 2000) and `end` (default latest complete period):

```json
{"target": "UNRATE", "predictors": ["CPIAUCSL", "INDPRO"], "start": "2000-01-01", "end": "2025-09-30"}
```

1. Names the target `target` and the explanatory series `predictor_1`... in request
   order, then adds five monthly candidate controls: INDPRO, FEDFUNDS, RSAFS,
   BUSLOANS and MCOILWTICO ([live.py](../../ml/src/antagonist_ml/ere/live.py)). A
   control the claim already uses enters as an explanatory series instead.
2. Fetches fresh observations for every series at one FRED vintage (today in
   `America/Chicago`). No data or fit cache is used.
3. Uses the coarsest of the claim series to choose a monthly, quarterly or
   calendar-year model. Faster inputs are grouped by observation date: the last
   stock observation, and the sum of flows (including flow indexes and annualized
   flows) under this project's modeling rule. No upsampling or gap filling.
   Daily-only/weekly-only and semiannual model calendars are not supported.
4. Runs the method in [selection.py](../../ml/src/antagonist_ml/ere/selection.py)
   with every explanatory series and control in the starting model: ADF chooses
   levels or one percentage change per series, BIC picks one common lag order, and
   whole predictor blocks are removed while BIC improves. The target's own lags are
   always kept.

A completed `result` has four parts ([summarize](../../ml/src/antagonist_ml/ere/live.py)):

| Field | Meaning |
|---|---|
| `explanatory` | Per explanatory series, in request order: `relevant` (still in the final model), and for a relevant one its `long_run_effect` and `direction` (`positive`/`negative`). The long-run effect is the sum of the series' lag coefficients divided by (1 − the sum of the target's own lag coefficients); when that denominator is not positive, both are null |
| `equation` | The final model: `target` (series and transform), `constant`, `terms` (each series kept, its transform and coefficients for lags 1, 2, ...; the target's own lags first) and a readable `text` |
| `sample` | Fitted `start`, `end`, `frequency` (`MS`/`QS`/`YS`) and `observations` |
| `data_vintage` | The FRED vintage date used |

Neither relevance nor direction is a significance test or a causal effect. Requests
may span up to 150 years; the minimum-history and regression checks still apply.
Two fits can run at once.

## Run locally

From the repository root, with `FRED_API_KEY` in the untracked root `.env`:

```powershell
uv run --project services/ere --locked --extra live --env-file .env python -m uvicorn antagonist_ere.main:app --host 127.0.0.1 --port 8003 --no-access-log
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8003/api/v2/relationships/analyze' -ContentType 'application/json' -Body '{"target":"UNRATE","predictors":["CPIAUCSL","INDPRO"]}'
```

Without a FRED key the service stays live but not ready. For the internal Compose
service:

```powershell
docker compose --profile ere up -d --build ere
docker compose logs ere
```

It listens at `http://ere:8003` inside the Compose network and publishes no host
port. To connect the application, set `ERE_API_URL=http://ere:8003` in the root
`.env` and recreate the API with `docker compose --profile ere up --build -d api web ere`.
A blank URL disables attachment. For Cloud Run, [pulumi/](pulumi/README.md) deploys
the service privately; only the API runtime service account can invoke it.

## Endpoints

| Endpoint | Behavior |
|---|---|
| `GET /api/v1/health` | Process liveness, without dependency calls |
| `GET /api/v2/ready` | 200 when a FRED key is configured; 503 `fred_unconfigured` otherwise. It does not contact FRED |
| `POST /api/v2/relationships/analyze` | Fresh fit or a typed refusal or failure (below) |
| `GET /docs`, `GET /openapi.json` | Generated service contract documentation |

| HTTP | `status` | Meaning |
|---|---|---|
| 200 | `completed` | `code: diagnostic_completed`, with the fit in `result` |
| 200 | `unsupported` | The series cannot be fitted, for example `too_many_predictors` (over three), `same_series` (repeated or equal to the target), `unknown_series`, `unsupported_model_frequency`, `missing_data`, `constant_series`, `singular_design` |
| 503 | `unavailable` | `fred_unconfigured`, or `busy` when two fits are already running |
| 502 / 504 | `error` | `provider_failure` / `acquisition_timeout` from FRED |
| 422 | | Malformed request; the response names no submitted values |
| 413 / 408 | | Body over 32 KiB / not received within ten seconds |

Responses disable caching. `ERE_ACQUISITION_TIMEOUT_SECONDS` (blank keeps 8, at
most 110) bounds the FRED fetch; keep it below the API's `ERE_TIMEOUT_SECONDS`.

## Logs

Logs are JSON lines on stderr from `src/antagonist_ere/logger.py`, a copy of the
API and RAG loggers. Each line carries `service: "ere"`, `severity` and, during a
request, `correlation_id`. A safe incoming `X-Request-ID` (1-64 of `A-Za-z0-9._-`)
becomes the correlation ID and is echoed; otherwise the server generates one. The
API client forwards its own request ID, so one request spans both services. Events
are `request_completed` (probes at DEBUG), `ere_live_analysis_completed` (status,
code, target, predictors, elapsed time) and `ere_request_invalid` (error count).
Logs never contain raw bodies, query strings, caller headers or credentials.

## Tests

Offline, with synthetic FRED responses and no Docker:

```powershell
uv run --link-mode copy --project ml --extra ere --locked --isolated python -m pytest -q tests/ml/test_ere_features.py tests/ml/test_ere_selection.py tests/ml/test_ere_history.py
uv run --link-mode copy --project services/ere --locked --extra live --isolated python -m pytest -q tests/ere tests/ml/test_ere_service_edges.py tests/contracts/test_ere_contracts.py
```

The same `ere` lane runs in the `tests` Docker target with networking disabled:

```powershell
docker build --target tests -f services/ere/Dockerfile -t antagonist-ere-service-tests .
docker run --rm --network none antagonist-ere-service-tests
```

After a Cloud Run deployment, `node services/ere/e2e-local-tester.js` checks the
deployed API -> ERE hop from your machine: an unauthenticated call is refused,
readiness and a real fit succeed with an ID token for the API runtime service
account, a daily-only pair is refused, and the request's `X-Request-ID` appears as
ERE's `correlation_id` in Cloud Logging. It needs `gcloud`, the Pulumi stacks (or
`ERE_URL`/`API_SA`) and `roles/iam.serviceAccountTokenCreator` for your user on the
API runtime service account; it never changes IAM.

## Integration boundary

`services/api/src/antagonist_api/orchestration/ere_adapter.py` calls the service
only for a passed factual gate with jointly asserted premises ("A and B therefore
C") and one non-predictive conclusion, each grounded to a single FRED series
([mapping](../../packages/contracts/src/antagonist_contracts/ere_mapping.py)).
The premise series are the explanatory series (each once, at most three) and the
conclusion series is the target, which no premise may share.
Factual claim dates do not bound the fit; see the
[routing handoff](../../docs/team/ERE_ROUTING_HANDOFF.md). All relationships share
one stage budget (`ERE_TIMEOUT_SECONDS`, default 10, at most 120) bounded by the
remaining analysis deadline. Every failure is recorded on the relationship and
leaves completed factual results unchanged.
