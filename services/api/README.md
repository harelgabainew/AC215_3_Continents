# Analysis API

The implemented path is reranked metadata retrieval -> exact ID/alias grounding
with explicit date/operator rules -> bounded official FRED observation requests ->
deterministic comparison, across a pinned 1,000-series catalog.
UNRATE, PAYEMS and CPIAUCSL also support reviewed natural-language aliases and amount claims.
DGS30 additionally accepts reviewed 30-year Treasury yield aliases. Relative dates
use one captured reference date and IANA time zone per analysis; ambiguous ranges
abstain. See [grounding time context](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/grounding-time-context.md).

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
is the sole source of verdicts. See [active integration](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/reranker-active.md).

New calculations: positive-baseline relative percentages, monthly year-over-year
comparisons, and complete calendar-year means for the three reviewed monthly
series. Missing months abstain. Retrieval metadata must match the catalog and
embedding/document versions; incompatible retrieval or provider failures return
503. Reranker failure instead preserves retrieval order and adds a warning.

Current scope and validation evidence: [1,000-series expansion](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/fred-1000-expansion.md).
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
