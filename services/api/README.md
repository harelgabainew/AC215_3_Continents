# Analysis API

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../../docs/milestones/ms4/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

The API accepts one person's argument, extracts its statements with Jev, retrieves
metadata for each eligible factual claim, compiles native checks, fetches bounded
FRED observations and runs the existing deterministic verifiers. Relationship
factual gates are separate from claim verdicts. Passed gates whose statements
ground to distinct series may receive an optional ERE predictor-selection fit,
computed on demand.
This context never changes a factual or causal verdict.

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
`/api/v1/analyze` need a Firebase ID token from an allowlisted Google account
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
the allowlist or without a verified Google email/provider. A public-key retrieval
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
| `AUTH_ALLOWED_EMAILS` | Comma-separated, case-insensitive verified Google email allowlist; an empty list admits nobody. |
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
`docker compose --profile ere up --build -d`. The ERE service needs `FRED_API_KEY`;
see its [setup](../ere/README.md). A blank URL disables attachment without
preventing factual verification. Deploy the API and frontend together.

`orchestration/ere_adapter.py` runs after factual gates. The shared pure mapper
accepts jointly asserted premises and one non-predictive conclusion, each grounded
to a single series, and sends the conclusion's FRED ID as `target` with up to three
distinct premise IDs as `predictors` (`POST /api/v2/relationships/analyze`).
Alternative series, either/or premises and more than three premise series remain
explicit unsupported cases.
Fits use the history from January 2000, not the user's short period, and do not
test causation.

All links share one ERE budget (`ERE_TIMEOUT_SECONDS`, default 10, at most 120)
within the existing 300-second pipeline deadline. Each link gets its own fit.
Timeout, cancellation, an unavailable service and invalid responses preserve every
completed factual result. `assessment_status` remains `not_assessed` even when
`ere_status` is `completed`.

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
It deploys only this API; the RAG service must already be reachable from Cloud Run.
