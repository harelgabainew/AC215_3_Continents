# The Antagonist

Metadata retrieval now uses sentence chunks while retaining the pinned catalog, exact-ID lookup and API-owned observation validation. See [D19](docs/decisions/D19-chunked-metadata-integration.md) and the [RAG setup](services/rag_api/README.md).

Evidence-grounded checking of quantitative economic claims.

The working app supports **exact observation comparisons for 1,000 popular FRED
series**, with **3,000 executable examples**. Natural-language names and
amount-of-change claims are also supported for U.S. unemployment (UNRATE),
nonfarm payroll employment (PAYEMS), and the consumer price index (CPIAUCSL).
It also supports relative percentage changes, monthly year-over-year comparisons,
and complete calendar-year averages for those three reviewed monthly series.
Reviewed 30-year Treasury yield names also resolve to DGS30.
The trained **MiniLM cross-encoder reranks retrieved metadata candidates**.
Exact-ID/reviewed-alias grounding and the deterministic verifier remain authoritative.
The older selector and verdict classifier are retired. See the
[October 18 release and validation](docs/milestones/ms2/reranker-active.md).

Before the staged grounding update, Martin's evaluation of all 174 original
team-authored golden sentences produced one correct numerical verdict and 173
interpretation abstentions (1/174 exact label matches). The first 20 labels were
jointly confirmed, while the application decided only one of those sentences.
See the [evaluation report](docs/research/evaluation-report.md) for the difference
between label review, retrieval ranking and end-to-end interpretation coverage.
The new staged integration adds reviewed metric phrases, thresholds, changes and
cross-series checks while preserving the original parser and evidence guards.
Current regression and live results are in the [golden integration report](golden_dataset/integration-report-2026-10-18.md).

See the [October 17 frontend release](docs/milestones/ms2/frontend-integration-2026-10-17.md)
for the canonical review workspace, cleanup and validation. The
[October 16 integration summary](docs/milestones/ms2/integration-update-2026-10-16.md)
records the preceding backend/model integration.

To understand how the implemented system fits together, read the
[technical architecture](docs/architecture/current-technical-architecture.md)
and [pipeline logic and flow](docs/architecture/claim-verification-flow.md).

## Run

Prerequisites: Docker Desktop with Linux containers, internet access, and a FRED
API key in the repository-root `.env`:

```dotenv
FRED_API_KEY=your_key_here
```

```powershell
docker compose up --build -d
python scripts/smoke_test.py
```

Open **http://127.0.0.1:5175**. The canonical interface is `apps/web`: submit a
**Single claim** (or use **Load example**) to review the verdict, evidence map,
calculations and provenance. Discussion and screenshot modes are explicitly demos.
The backend's searchable examples catalog is not yet connected to this interface.

See the [frontend guide](apps/web/README.md) for development, containers and browser
tests, and the [component/CSS review](docs/engineering/frontend-component-review.md)
for the completed cleanup and retained components. The previous frontend is preserved in
Git history (`a9f62a7:apps/web-legacy`).

| Component | Dockerfile | Local endpoint |
|---|---|---|
| React frontend / Nginx | `apps/web/Dockerfile` | http://127.0.0.1:5175 |
| Analysis API, rule grounder and verifier | `services/api/Dockerfile` | http://127.0.0.1:8002/docs |
| Metadata search API | `services/rag_api/Dockerfile` | http://127.0.0.1:8001/docs |
| Metadata ingestion job | Reuses the RAG image | No HTTP port |

The selected MiniLM model has a separate [locked CPU training job](experiments/harel/semantic-grounding-2026-10/TRAINING.md),
outside the default stack. It trains only the reranker and writes a new artifact;
the existing reviewed runtime model is not replaced automatically.

First boot downloads the embedding model and indexes the pinned metadata.
Subsequent boots reuse the completed index. All three runtime services should
be healthy; ingestion should finish with `Exited (0)`.
`docker compose down` stops the stack and retains its volumes.

## What is supported

```text
The U.S. unemployment rate increased from May 2024 to June 2024.
The U.S. total nonfarm payroll employment increased from May 2024 to June 2024.
The U.S. consumer price index decreased from May 2024 to June 2024.
UNRATE increased by 0.2 percentage points from May 2024 to June 2024.
PAYEMS increased by 87000 jobs from May 2024 to June 2024.
GDPC1 increased from 2024-01-01 to 2024-04-01.
DGS10 decreased from 2024-05-01 to 2024-06-03.
UNRATE increased by 5.13% from May 2024 to June 2024.
CPIAUCSL increased year over year in June 2024.
UNRATE annual average increased from 2023 to 2024.
```

All catalog IDs accept exact ISO observation dates. Monthly series also accept
full month names or YYYY-MM. A quarterly observation date selects the published
quarterly value; it does not compute an aggregation. Missing dates/values abstain
rather than being replaced by a nearby date.

Unemployment changes use percentage points. Payroll counts use FRED's thousands
of persons, with explicit conversion for a claim stated in jobs. CPI changes use
index points; a CPI level is not an inflation rate.

Percent changes use `(b-a)/a*100`, require a positive baseline, and round half up
to the stated claim precision (at most six decimal places). Annual averages use
all 12 monthly observations per calendar year; incomplete years abstain.

The grounder uses exact catalog IDs and reviewed aliases. Dates, operations,
units and scope checks use explicit rules. The retired logistic-regression
selector no longer accepts additional synonyms. Causality, unrestricted
paraphrases and historical first-release claims remain unsupported.

Relative dates and expanded wording are supported with explicit time context: [grounding time guide](docs/milestones/ms2/grounding-time-context.md). The API captures the submission clock and browser time zone; a historical reference date can be supplied. Date ranges without an agreed comparison, incomplete periods and daily wording for monthly series abstain. Missing dates never select the nearest available observation.

## Data flow and storage

```text
Pinned FRED metadata -> clean notes -> embeddings -> Chroma
Claim -> metadata retrieval -> MiniLM candidate reranking -> exact ID/alias grounding
      -> required exact FRED observations -> exact deterministic calculation -> frontend
```

- `configs/fred_catalog.json`: the 1,000-series metadata export, ranked by popularity.
- `configs/catalog.yaml`: reviewed aliases, monthly pilot units and the reviewed fiscal-year observation calendar.
- `configs/metric_phrases.json`: reviewed compositional metric vocabulary and interpretation alternatives.
- `ml/data/examples/fred_popular_1000.jsonl`: 3,000 generated claims with grounding labels.
- `the-antagonist_chroma`: metadata, documents and embeddings. No observation histories.
- `the-antagonist_hf-cache`: embedding model files.

Live numerical observations use the exact points required by the interpreted
metrics, or two bounded 12-month windows for legacy annual means. Nothing downloads or stores all 1,000 histories.
The retired selector/verdict datasets and training code are preserved in Git
at `60acff1`; see [retirement and recovery](docs/research/retired-models.md).
The 3,000 catalog templates have **no assumed truth labels**; their verdict is
computed live.

Recorded test evidence is kept separately and never used as an API fallback.

Explicit IDs use an exact index lookup. Reviewed metric names get priority over
semantic neighbors. Other search candidates come from Martin's embedding search.
Responses disclose the match method; its score is never a truth probability.

## Refresh metadata and examples

These are explicit development commands, not startup downloads:

```powershell
uv run --project services/api --locked --env-file .env python scripts/refresh_fred_catalog.py
uv run --project services/api --locked python scripts/generate_examples.py
docker compose up --build -d
```

A metadata content hash selects a separate Chroma collection. Previous collections
remain available; a refresh does not overwrite their vectors. A partial initial
build resumes, and readiness requires every catalog ID.

## Test and evaluate

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
python scripts/smoke_test.py
uv run --project services/api --locked python scripts/evaluate_baseline.py --live-retrieval
```

[Validation and limitations](docs/milestones/ms2/fred-1000-expansion.md) ·
[Test guide](tests/README.md) · [Contracts](packages/contracts/README.md)

The 30-example rule evaluation remains a development regression set. Independent
human evaluation and broader language/calculation coverage remain unfinished.

## Active candidate reranker

MiniLM is the project's remaining fine-tuned runtime model. RAG scores up to
five retrieved documents and returns their reordered candidates. Exact IDs and
reviewed aliases retain priority; explicit real/nominal dollar units constrain
ordering. Distances, documents and candidate membership remain unchanged.

`RERANKER_MODE=active` is the default. It requires an exported local checkpoint;
a fresh checkout without weights falls back to retrieval and discloses
`unavailable`. Check `/ready.reranker.available` as well as ordinary readiness.
Use `shadow` to compare without applying scores, or `off` to roll back.
See [export and startup](services/rag_api/README.md#candidate-reranker),
[release validation](docs/milestones/ms2/reranker-active.md) and
[D22](docs/decisions/D22-active-reranking-and-model-retirement.md).

The API grounds exact IDs and reviewed metric phrases, and computes verdicts
deterministically. Contract v0.8.0 records extended interpretations separately in
`verification_check`; the v0.7.0 retirement of `verdict_model` remains in effect. `model_version` identifies a reranker actually applied to
the request's candidates, or is null; the parser has its own version.
The [A/B/C/D experiments](experiments/harel/semantic-grounding-2026-10/README.md)
preserve methods, evidence and failures. B/C/D are not runtime models.

```powershell
uv run --project services/api --locked python scripts/smoke_calculations.py --output artifacts/calculations-live.json
```

Martin built metadata acquisition, cleaning, embeddings and Chroma search. Harel
requested this integration and expansion; Pam's runtime workstream and broader
milestone plans remain in the [project guide](docs/PROJECT_GUIDE.md) and
[tracker](docs/PROJECT_TRACKER.md). Local implementation does not imply team review,
a published deployment or completion of all MS2 tasks.
