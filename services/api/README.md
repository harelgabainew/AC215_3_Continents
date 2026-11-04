# Analysis API

The implemented path is reranked metadata retrieval -> exact ID/alias grounding
with explicit date/operator rules -> bounded official FRED observation requests ->
deterministic comparison, across a pinned 1,000-series catalog.
UNRATE, PAYEMS and CPIAUCSL also support reviewed natural-language aliases and amount claims.
DGS30 additionally accepts reviewed 30-year Treasury yield aliases. Relative dates
use one captured reference date and IANA time zone per analysis; ambiguous ranges
abstain. See [grounding time context](../../docs/milestones/ms2/grounding-time-context.md).

- `GET /api/v1/health`: process liveness, no external requests.
- `GET /api/v1/ready`: executes the example through retrieval and FRED; 503 until it works.
- `POST /api/v1/analyze`: one text claim; returns contract v0.8.0.
- `GET /api/v1/examples`: all 1,000 series with three executable examples each; no numeric values.
- 422: invalid request; 501: discussion input; 503: dependency failure.
- 200: supported/refuted claim or a reasoned abstention. Service failure never becomes a verdict.

Start everything from the repository root with `docker compose up --build -d`.
The API is at http://127.0.0.1:8002/docs; the frontend uses its same-origin proxy.

For local API development while Docker serves retrieval:

```powershell
$env:PYTHONPATH = 'services/api/src'
$env:RAG_API_URL = 'http://127.0.0.1:8001'
uv run --project services/api --locked --env-file .env python -m uvicorn antagonist_api.main:app --port 8003
```

The server reads `FRED_API_KEY` from its environment. It does not read or expose
the root .env itself. Compose and the explicit uv flag load that file.
The API does not load trained artifacts or mount `artifacts/`. The former
`GROUNDING_MODEL_PATH` and `VERDICT_MODEL_PATH` settings are removed.
RAG owns MiniLM inference; its optional `reranking` provenance passes through
`SeriesCandidate` separately from cosine distance. `model_version` identifies
the applied reranker, or is null. Grounding remains rule-based and the verifier
is the sole source of verdicts. See [active integration](../../docs/milestones/ms2/reranker-active.md).

New calculations: positive-baseline relative percentages, monthly year-over-year
comparisons, and complete calendar-year means for the three reviewed monthly
series. Missing months abstain. Retrieval metadata must match the catalog and
embedding/document versions; incompatible retrieval or provider failures return
503. Reranker failure instead preserves retrieval order and adds a warning.

Current scope and validation evidence: [1,000-series expansion](../../docs/milestones/ms2/fred-1000-expansion.md).
Tests: [root test guide](../../tests/README.md).

The staged golden-grounding integration adds reviewed metric phrases, common
comparison wording, thresholds, directed amount changes, monthly year-over-year
rates and reviewed cross-series comparisons. `ClaimSpec.verification_check`
explicitly records the additional interpretation; the original grammar and its
relative-date, exact-amount and annual-mean behavior remain in place.
`verification/compositional_verifier.py` validates all required observations and
provenance before exact rational arithmetic. All alternative readings must agree.
Unknown wording requests clarification rather than proving catalog absence.

The retrieval adapter supplements semantic candidates with real indexed exact-ID
records for independently recognized metrics. It still validates chunk/catalog
provenance, and never manufactures an indexed candidate. No runtime imports an
experiment or the golden answer specifications. See the
[dataset integration report](../../golden_dataset/integration-report-2026-10-18.md).

## Implementation map and next boundary

The active routes are defined in `src/antagonist_api/main.py`.
`orchestration/analysis_pipeline.py` composes `retrieval.py`, the shared ML
grounder, `observations.py` and the deterministic modules under `verification/`.
`logger.py` supplies the logging behavior below.

The separate `routes/`, `models/`, `config.py` and `dependencies.py` files are
comment-only scaffolds; they are not alternative active implementations.
Discussion and multimodal modules are also placeholders. The
[MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md) makes argument extraction,
independent subclaim checks, ERE client integration and an evidence-preserving
explanation upcoming work. Harel and Martin share that implementation; Pam owns
cloud deployment. Until it lands, discussion requests still return 501 and the
API does not serve ERE predictions.

## Logs

Both this API and the RAG service write one JSON object per line to stdout
(`python-json-logger`, configured in `logger.py`). Every line has `service`,
`levelname`, `name` and `message`; lines written during a request also carry a
`correlation_id`. It is taken from an incoming `X-Request-ID` header (or
generated), returned in the response header and forwarded to the RAG service,
so one claim can be followed across both:

```powershell
docker compose logs api rag_api | Select-String '"correlation_id": "<id>"'
```

Each request logs `request_completed` (method, path, status, duration). Health
and readiness probes log at DEBUG unless they fail. `analysis_completed` records
the verdict, eligibility, reason codes, chosen series, candidates and per-stage
timings; `analysis_failed`, `rag_search_failed` and `fred_request_failed`
identify the failing stage. Claim text is never logged (REQ-NFR-004): only its
SHA-256 and length. The FRED key is never logged; `httpx` request logging is
capped at WARNING because FRED URLs contain it. Set `LOG_LEVEL=DEBUG` to include
probes and per-call RAG/FRED timings.
