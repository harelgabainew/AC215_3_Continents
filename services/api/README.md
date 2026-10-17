# Analysis API

The implemented path is metadata retrieval -> rule or trained series selection
with explicit date/operator rules -> two bounded official FRED requests ->
deterministic comparison, across a pinned 1,000-series catalog.
UNRATE, PAYEMS and CPIAUCSL also support reviewed natural-language aliases and amount claims.
DGS30 additionally accepts reviewed 30-year Treasury yield aliases. Relative dates
use one captured reference date and IANA time zone per analysis; ambiguous ranges
abstain. See [grounding time context](../../docs/milestones/ms2/grounding-time-context.md).

- `GET /api/v1/health`: process liveness, no external requests.
- `GET /api/v1/ready`: executes the example through retrieval and FRED; 503 until it works.
- `POST /api/v1/analyze`: one text claim; returns contract v0.6.0.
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
For local development, override `GROUNDING_MODEL_PATH` with the absolute host
model path; `/app/artifacts/...` is a Docker-only path. Also override
`VERDICT_MODEL_PATH` if enabled. See the root training guide.

`VERDICT_MODEL_PATH` enables a four-label classifier in shadow mode. Its prediction
is returned separately as `claim_results[].verdict_model`; it cannot override the
deterministic verdict. [Training, semantics and limits](../../docs/milestones/ms2/verdict-model.md).

New calculations: positive-baseline relative percentages, monthly year-over-year
comparisons, and complete calendar-year means for the three reviewed monthly
series. Missing months abstain. A configured model must load and match the
catalog/embedding versions; missing or incompatible artifacts return 503.

Current scope and validation evidence: [1,000-series expansion](../../docs/milestones/ms2/fred-1000-expansion.md).
Tests: [root test guide](../../tests/README.md).
