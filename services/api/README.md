# Analysis API

**MS4 review candidate:** [configurable abstention, distributed request limits,
proxy trust and saved-history boundaries](../../docs/engineering/ms4-review-safeguards.md).
Defaults preserve the 0.65 interpretation threshold. The separate `offline`
Docker target serves labelled bundled examples; the production `runtime` image
does not contain demo fixtures. Hosted API startup requires Firebase authentication.

**December 12 reliability changes:** derived year-over-year
percentages no longer inherit the underlying series' count/currency scale.
Explicit incomplete/uncertain extraction and overflow remain partial through
Claim and Discussion completion and recovery; completed facts are retained.
Coverage-only Discussion omissions do not create a new recovery capability.
Final writer packets carry source-owned coverage, uncertainties and existing
vintage warnings (`discussion-cases-15`, `discussion-grounded-roles-8`,
`claim-assessment-6`). The argument executor requests twenty metadata candidates;
this does not expand the reranker's five-candidate scoring window. Structured
stage diagnostics omit raw text and credentials. Public schemas, thresholds,
ERE behavior and retry limits are unchanged. Existing stored reports are not
rewritten; runtime fingerprints already distinguish changed implementations.

**December 12 follow-up:** grounding failures now explain
known missing fields or unsupported operations using the recorded issue details.
The first-pass Jev path can select the existing `range_high`/`range_low` checker
for highest/lowest statements. It requires one measure, explicit boundary/target
dates and clear inclusion semantics; bare `since` remains a clarification.
The checker covers every intervening observation, allows ordinary ties and requires
2–120 monthly or quarterly observations. Source-defined year-over-year ranges also
require each month's prior-year baseline. No dates are inferred for undated headlines.
Prompt deduplication was tested and rejected; production prompts retain their
existing shared instructions. The 0.65 grounding threshold and bounded retry stay unchanged.

**MS4 release:** deployment revisions, enabled settings and hosted acceptance are
recorded in the [release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md).
The dated Phase 3–6 notes below retain their original checkpoint status.

**Phase 6 implementation:** `ERE_MODEL_CONTEXT=true` routes eligible passed gates
to v3 (higher priority than `ERE_ON_DEMAND`). Claim, each Discussion source and
post-evidence recovery use the same adapter. Recovery fits the merged evidence
once and retains genuinely unchanged facts/model receipts. New optional
`ere_model` records coexist with legacy readers. Prompts are now
`discussion-cases-13` / `claim-assessment-5`; report shapes remain `case-3` /
`claim-assessment-2`. Full fit diagnostics remain stored; agent packets omit only
the bulky full report and redundant coverage ID arrays. The conservative context
allowance is 131072, with existing request/output and financial limits preserved.
See [Phase 6](../../docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md).

**December 1 selected redesign:** [Option A - Finding first](../../docs/milestones/ms4/documents/PHASE5_OPTION_A_IMPLEMENTATION.md) is implemented
locally. New Discussion `case-3` and Claim `claim-assessment-2` reports include cited
headlines, with short explanations and expandable evidence. Prompts are
`discussion-cases-10` and `claim-assessment-3`. Older reports remain readable without
regeneration; input, live evidence and optional recovery retain their flow.
The earlier implementation notes below describe their dated versions. Not pushed
or deployed.

**December 1 Phase 5:** `PHASE5_REPORTS_ENABLED=true` enables versioned source-side
case membership, deterministic coverage and compact case/arbiter prompts.
`CLAIM_ASSESSMENT_ENABLED=true`, with Claim preparation enabled, advertises the
assessment capability for new sessions. Owner-protected
`POST /api/v1/preparations/{id}/assessment` accepts `expected_revision` and an
`Idempotency-Key`, then queues the existing worker with `work=assess`. Completed
facts survive unavailable/rejected prose; fingerprints prevent stale publication.
Both flags default off and must match API/private-worker configuration. No new
runtime dependencies or cloud resources are added. See the
[implementation and validation report](../../docs/milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md).

**December 1 local correction:** `discussion-2.0` accepts `evidence_first: true`
for initial ArgumentPipeline verification, followed by optional one-round recovery
before role generation. With preparation enabled, `/preparations/capabilities`
advertises `single_claim_recovery: true`: new Claim sessions run ArgumentPipeline
first in the existing preparation worker, then allow one optional `/recover`
action. Completed evidence is retained server-side. Disabled preparation still
uses `/analyze`; historical sessions remain available. See
[Single Claim implementation and checks](../../docs/milestones/ms4/documents/SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md).

**Phase 4 local candidate:** [Shared Discussion preparation and cloud execution definitions](../../docs/architecture/discussion-preparation-flow.md) are implemented behind default-off flags. Offline validation is complete; real-provider/cloud acceptance is deferred at Harel's request. No deployment or publication is implied.

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../../docs/milestones/ms4/documents/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

The API accepts one person's argument, extracts its statements with Jev, retrieves
metadata for each eligible factual claim, compiles native checks, fetches bounded
FRED observations and runs the existing deterministic verifiers. Relationship
factual gates are separate from claim verdicts. Passed gates may receive an
optional ERE predictor-selection diagnostic when their exact metrics match a
frozen report. This context never changes a factual or causal verdict.

See the [implemented argument flow](../../docs/architecture/argument-verification-flow.md)
for exact stages, limits, UI behavior and source files.

The separately gated [Discussion Live job API](../../docs/architecture/discussion-verification-flow.md)
adds `GET /api/v1/discussions/capabilities`, `POST /api/v1/discussions`,
`GET /api/v1/discussions/{job_id}` and `POST /api/v1/discussions/{job_id}/cancel`.
Submission requires an `Idempotency-Key`; owner checks apply to every job read/write.
Local operation uses an explicit development identity and shared SQLite volume;
hosted configuration requires Firebase identity, Firestore and private task workers.
`/analyze` retains its existing contract and still rejects discussion input.
See [local/cloud operations](../../infra/runbooks/discussion.md) and the
[dated validation record](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/README.md).

- `GET /api/v1/health`: process liveness; no external calls.
- `GET /api/v1/ready`: a small live Jev/RAG/FRED example; 503 until it works.
- `POST /api/v1/analyze`: `input_type: single_claim`, one person's argument;
  returns contract 0.10.0 with zero to six statement executions, independent results
  and separate relationship context.
- `GET /api/v1/examples`: 1,000 catalog series and template examples, no values;
  template availability does not certify model extraction accuracy.
- 422: invalid input. 501: multi-person discussion. 503: extraction or total
  dependency failure. Partial per-claim failures stay visible in a 200 response.
- A calculated `REFUTED` result is a factual outcome, not an operational failure.

## Opt-in Claim preparation

The local Phase 3 candidate adds `/api/v1/preparations` with a separate durable
worker. **Default off; acceptance remains open.** See the
[flow](../../docs/architecture/claim-preparation-flow.md) and
[validation report](../../docs/milestones/ms4/documents/PHASE3_IMPLEMENTATION_REPORT.md).
The existing `/analyze` and Discussion routes remain available.

Routes under that prefix: `GET /capabilities`, `POST /`, `GET /{id}`,
`POST /{id}/answers`, `/execute`, `/cancel`, and `/retry`. Create, answer and retry
use `Idempotency-Key`; mutations use the current `expected_revision`. Execute
accepts `allow_partial: true` only as an explicit user choice. The browser never
submits executable ClaimSpecs. Authentication uses the existing Firebase owner,
or the explicitly configured local SQLite development principal.

`CLAIM_PREPARATION_ENABLED=true` enables the API and separate worker entrypoint:
`python -m antagonist_api.preparation.runtime`. Both need the same store and
model/config values. Only the worker needs proposer/Jev/FRED credentials.
All ordinary usage remains subject to the shared daily allowance and cumulative
per-session limits. Private evaluation scripts do not change application defaults.

Local Compose, with the existing root `.env` configured:

```sh
docker compose -f compose.yaml -f compose.discussion.yaml -f compose.preparation.yaml --profile discussion --profile preparation up -d --build api web claim_preparation_worker
```

For a Vertex proposer, also add `-f compose.vertex.yaml` and
`-f compose.preparation.vertex.yaml` before the profile/options and configure
`DISCUSSION_ADC_PATH`. These files mount ADC read-only into the appropriate workers;
credentials are not copied into images. The original `.env` generation provider,
model, project, location and limits must already be configured. Compose merge
and credential mount targets were checked locally; this is not a Pulumi change.

The new worker polls its own namespace; it does not process Discussion jobs.
Waiting releases processing capacity. Sessions expire after 24 hours. The
existing local Discussion worker's SQLite purge removes expired store documents;
without that purge process expiry remains logical. Cloud deployment/TTL for the
new workflow is not part of this increment. Roll back by removing the preparation
overlays and disabling the capability; retain stored evidence and usage.

## Example request and response

`POST /api/v1/analyze` request body (`AnalyzeRequest` in
[contracts](../../packages/contracts/src/antagonist_contracts/models.py)):

| Field | Type | Notes |
|---|---|---|
| `text` | string, 1–8,000 characters | Required. One person's argument |
| `input_type` | `"single_claim"` or `"discussion"` | Default `single_claim`; `discussion` returns 501 |
| `reference_date` | `YYYY-MM-DD` or null | Anchors relative dates such as "last month"; default is the request date |
| `time_zone` | IANA name | Default `UTC`, for example `America/Denver` |

Local stack (no sign-in):

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8002/api/v1/analyze -ContentType "application/json" `
  -Body '{"text":"The U.S. unemployment rate increased from May 2024 to June 2024.","input_type":"single_claim"}'
```

With `AUTH_MODE=firebase`, `/api/v1/ready`, `/api/v1/examples` and
`/api/v1/analyze` need a Firebase ID token from a verified Google account admitted by the configured access policy
(see [auth](../auth/pulumi/README.md)). `/api/v1/health`, `/docs`,
`/redoc` and `/openapi.json` are not protected by this application dependency.
For the Cloud Run deployment:

```sh
curl -X POST "$API_URL/api/v1/analyze" \
  -H "Authorization: Bearer $API_TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"The U.S. unemployment rate increased from May 2024 to June 2024.","input_type":"single_claim"}'
```

Response (200, `AnalysisResponse` contract 0.10.0), shortened from a live cloud
run on November 11, 2026:

```json
{
  "schema_version": "0.10.0",
  "analysis_id": "7812cf1a-a3dc-4ff6-921f-63c4bacfeaf6",
  "execution_mode": "live",
  "submitted_text": "The U.S. unemployment rate increased from May 2024 to June 2024.",
  "claim_results": [
    {
      "claim": {
        "claim_id": "C1",
        "series_id": "UNRATE",
        "period_a": "2024-05-01",
        "period_b": "2024-06-01",
        "operator": "higher",
        "unit": "Percent"
      },
      "eligibility": "in_scope",
      "verdict": "SUPPORTED",
      "observations": [
        {"series_id": "UNRATE", "date": "2024-05-01", "value": "3.9", "source_url": "https://fred.stlouisfed.org/series/UNRATE"},
        {"series_id": "UNRATE", "date": "2024-06-01", "value": "4.1", "source_url": "https://fred.stlouisfed.org/series/UNRATE"}
      ],
      "calculation": {
        "operation": "UNRATE 2024-05, 2024-06: 4.1 higher 3.9 — holds",
        "result": "0.2",
        "unit": "percentage points"
      },
      "explanation": "All reviewed readings agree: the claim is supported. ..."
    }
  ],
  "argument": {"...": "extracted statements and links"},
  "executions": ["..."],
  "relationships": [],
  "warnings": [],
  "time_context": {"...": "reference date and time zone used"}
}
```

`verdict` is `SUPPORTED`, `REFUTED`, `INSUFFICIENT_EVIDENCE` or null when the
claim is not checked; `reasons` explains abstentions. The full response is in the
[cloud deployment evidence](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/analyze-response.json).
Sign-in errors use `{"error": {"code": ..., "message": ...}}`: 401
`UNAUTHENTICATED` without a valid token and 403 `FORBIDDEN` for an account not on
the allowlist when that policy is selected, or without a verified Google email/provider. A public-key retrieval
failure returns 503 `DEPENDENCY_UNAVAILABLE`.
Interactive schema docs are served at `/docs` (locally http://127.0.0.1:8002/docs).

Start from the repository root with `docker compose up --build -d`. The backend
requires `JEV_API_KEY` and `FRED_API_KEY`. Compose loads the root `.env`; the server
only reads its environment. API docs: http://127.0.0.1:8002/docs.

## Authentication and service configuration

| Environment input | Implemented behavior |
|---|---|
| `AUTH_MODE` | Blank disables user authentication; `firebase` enables Firebase ID-token checks. `AUTH_ENABLED` is not read. |
| `FIREBASE_PROJECT_ID` | Required with Firebase mode; fixes the accepted token audience and issuer. RS256 signatures use Google's cached public keys. |
| `AUTH_ACCESS_POLICY` | `allowlist` (default) or `public`; public admits every verified Google account, still requiring a valid Firebase token. |
| `AUTH_ALLOWED_EMAILS` | Comma-separated, case-insensitive email list, used only under `allowlist`; an empty list admits nobody under that policy. |
| `CORS_ALLOWED_ORIGINS` | Comma-separated browser origins for direct API access; permits GET/POST and authorization/content/request-ID headers, and exposes `X-Request-ID`. Not needed for the same-origin Compose proxy. |
| `RAG_API_URL`, `RAG_AUTH` | Metadata-service origin; `RAG_AUTH=google-id-token` obtains a cached metadata-server ID token with that HTTPS origin as audience. |
| `ERE_API_URL`, `ERE_AUTH` | Optional report-service origin; `ERE_AUTH=google-id-token` uses a separate cached metadata-server ID token for that HTTPS origin. Blank URL disables report attachment. |

Firebase user tokens and Cloud Run service-identity tokens are different
credentials. The API does not forward the browser's token to RAG or ERE.
Cloud Run IAM checks service tokens before requests reach those containers.
The [API stack](pulumi/README.md) wires the identities and invocation grants.
Root Compose passes neither the user-auth/CORS inputs nor `RAG_AUTH`/`ERE_AUTH`;
putting them in `.env` alone does not enable them in those containers. Local
`uv` processes can read them when loaded explicitly.

For local development with a running RAG service:

```powershell
$env:PYTHONPATH = 'services/api/src'
$env:RAG_API_URL = 'http://127.0.0.1:8001'
uv run --project services/api --locked --env-file .env python -m uvicorn antagonist_api.main:app --port 8002
```

Jev uses a thin backend `httpx` adapter matching the tested System One protocol;
no SDK dependency or separate experiment environment is required. Credentials
never enter browser variables. `argument_pipeline.py` owns the runtime path;
`argument_gate.py` owns factual prerequisites. The old regex grounder and
`analysis_pipeline.py` were removed from runtime. No silent fallback exists.

The request supports up to six extracted propositions within 240 tokens and
8,000 characters. Negation, hypothetical statements and OR alternatives are
explicitly skipped or returned for clarification. Conflicting model selections
cannot turn an OR alternative into an independently asserted factual claim.

Each analysis owns its acquisition state. Jev has a 64-call/180-second session
budget with three concurrent sessions. RAG lookups and FRED requests share the
300-second analysis deadline; every FRED HTTP attempt, including a current-only
retry, counts against the 256-request limit. Browser cancellation prevents
subsequent model, retrieval and observation requests; an in-flight HTTP request
can still finish within its timeout. API response timeout is 310 seconds.

## Optional ERE statistical context

Set `ERE_API_URL=http://ere:8003` in the root `.env` and start with
`docker compose --profile ere up --build -d`. The ERE service requires a verified
selection bundle; see its [setup](../ere/README.md). A blank URL disables attachment
without preventing factual verification. Deploy the API and frontend together.

`orchestration/ere_adapter.py` runs after factual gates. The shared pure mapper
accepts one premise expressed as an explicit adjacent-month CPIAUCSL percentage
change and one UNRATE level comparison, each with a single resolved series.
Ordinary year-over-year inflation, alternative series and joint multi-premise
links remain explicit unsupported cases. Reports describe their full fitted
window; they do not refit or test causation for the user's short period.

All links share a ten-second ERE budget within the existing 300-second pipeline
deadline. Identical metric/window requests reuse a validated report within the
analysis. Timeout, cancellation, unavailable artifacts and invalid service
responses preserve every completed factual result. `assessment_status` remains
`not_assessed` even when `ere_status` is `completed`.

The RAG service owns embeddings and the trained cross-encoder. Retrieved metadata
still must match the pinned catalog/chunk/embedding provenance. Candidate scores
are not truth probabilities. Model metadata is preserved separately from Jev's
`grounding.model`, prompt and compiler versions.

Structured logs carry request correlation through retrieval, Jev stages and
argument completion. Logs contain model identity, stage timing and token usage;
no raw argument, provider response or credentials. HTTP client logs stay at WARNING.
Use `docker compose logs api rag_api` to inspect the same `X-Request-ID`.

The API, RAG and ERE loggers emit JSON with `service`, Cloud Logging `severity`
and request `correlation_id`. Safe incoming `X-Request-ID` values (1–64
letters/digits/`._-`) are reused and echoed; otherwise one is generated.
Retrieval and ERE clients forward it. Request completion events include path,
method, status and duration; successful health/readiness probes are DEBUG.
See the [November 11 cloud record](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
for an observed API/RAG trace and authenticated FRED-backed result. That recorded
deployment had `RERANKER_MODE=off`; it does not establish trained-reranker
deployment, held-out ERE quality or a returned browser verdict.

Validation: [test guide](../../tests/README.md). Run the opt-in live smoke with
`uv run --env-file .env --project services/api --locked python scripts/smoke_arguments.py --output <new-directory>`.

Cloud Run deployment code (Pulumi, JavaScript) is in [pulumi/](pulumi/README.md).
It deploys the API and opt-in private Discussion/Claim worker infrastructure; the RAG service must already be reachable from Cloud Run.
