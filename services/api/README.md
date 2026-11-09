# Analysis API

The API accepts one person's argument, extracts its statements with Jev, retrieves
metadata for each eligible factual claim, compiles native checks, fetches bounded
FRED observations and runs the existing deterministic verifiers. Relationship
factual gates are separate from claim verdicts. Passed gates may receive an
optional ERE predictor-selection diagnostic when their exact metrics match a
frozen report. This context never changes a factual or causal verdict.

See the [implemented argument flow](../../docs/architecture/argument-verification-flow.md)
for exact stages, limits, UI behavior and source files.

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

Start from the repository root with `docker compose up --build -d`. The backend
requires `JEV_API_KEY` and `FRED_API_KEY`. Compose loads the root `.env`; the server
only reads its environment. API docs: http://127.0.0.1:8002/docs.

For local development with a running RAG service:

```powershell
$env:PYTHONPATH = 'services/api/src'
$env:RAG_API_URL = 'http://127.0.0.1:8001'
uv run --project services/api --locked --env-file .env python -m uvicorn antagonist_api.main:app --port 8003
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

Validation: [test guide](../../tests/README.md). Run the opt-in live smoke with
`uv run --env-file .env --project services/api --locked python scripts/smoke_arguments.py --output <new-directory>`.

Cloud Run deployment code (Pulumi, JavaScript) is in [pulumi/](pulumi/README.md).
It deploys only this API; the RAG service must already be reachable from Cloud Run.
