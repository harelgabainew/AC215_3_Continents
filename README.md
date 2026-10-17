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
A trained three-series selector is available alongside the rule baseline.
The main learned target is now a **four-class verdict model**, evaluated beside
the authoritative deterministic verifier. [Model, dataset and commands](docs/milestones/ms2/verdict-model.md).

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

The default grounder uses rules. With `GROUNDING_MODEL_PATH` configured, a small
trained classifier selects among UNRATE, PAYEMS, CPIAUCSL and rejection; explicit
catalog IDs still use exact rules. Date/operator parsing and semantic scope
guards remain explicit. Causality, unrestricted paraphrases and
historical first-release claims remain unsupported. Indexed metadata describes
each series; an explicit ID does not assert that every series measures the same
population, calendar or economic concept.

Relative dates and expanded wording are supported with explicit time context: [grounding time guide](docs/milestones/ms2/grounding-time-context.md). The API captures the submission clock and browser time zone; a historical reference date can be supplied. Date ranges without an agreed comparison, incomplete periods and daily wording for monthly series abstain. Missing dates never select the nearest available observation.

## Data flow and storage

```text
Pinned FRED metadata -> clean notes -> embeddings -> Chroma
Claim -> metadata retrieval -> rule or trained series selection + date/operator rules
      -> two bounded FRED requests -> exact deterministic calculation -> frontend
                                  -> four-class verdict model (evaluation only)
```

- `configs/fred_catalog.json`: the 1,000-series metadata export, ranked by popularity.
- `configs/catalog.yaml`: reviewed aliases (including DGS30), with detailed definitions and amount units for the three monthly pilot series.
- `ml/data/examples/fred_popular_1000.jsonl`: 3,000 generated claims with grounding labels.
- `the-antagonist_chroma`: metadata, documents and embeddings. No observation histories.
- `the-antagonist_hf-cache`: embedding model files.

Live numerical observations use two single-date requests, or two bounded
12-month windows for annual means. Nothing downloads or stores all 1,000 histories.
The separate 288-case series-selection dataset saves only its source points,
labels and provenance for reproducibility. The verdict dataset contains 1,206
synthetic cases derived from those recorded points and explicitly marked mutations.
The original 3,000 catalog templates
have **no assumed truth labels**; their verdict is computed live.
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

The 30-example rule evaluation remains a development regression set. The trained
pilot has grouped synthetic validation/test splits; independent human evaluation
and broader language/calculation coverage remain unfinished.

## Optional shadow reranker

The RAG service can load the trained cross-encoder and log an alternative order
for its five candidates. Search responses, grounding, calculations and verdicts
remain unchanged. It defaults to off and needs an exported local checkpoint.
See [export, enable and rollback](services/rag_api/README.md#optional-shadow-reranker)
and [the integration validation](docs/milestones/ms2/reranker-shadow.md).
[D21](docs/decisions/D21-shadow-series-reranker.md) records the shadow-only decision;
the [A/B/C/D experiments](experiments/harel/semantic-grounding-2026-10/README.md)
retain methods, datasets, improvements and failures. B/C/D are not runtime models.

## Train and enable the verdict model

The main model predicts SUPPORTED, REFUTED, NO_CONCLUSION or OUT_OF_SCOPE from
the interpreted claim and numerical evidence. Its decision-tree baseline uses
1,206 synthetic cases with grouped train/validation/test splits. The deterministic
verifier still supplies the displayed verdict; the model prediction is shown
separately in **Definition & provenance**.

Model weights are excluded from Git. After starting the base stack above:

```powershell
docker compose --profile training run --build --rm train-verdict
```

Set `VERDICT_MODEL_PATH=/app/artifacts/verdict-v1/model.json` in root `.env`, then:

```powershell
docker compose up --no-deps --build -d api
docker compose restart web
uv run --project services/api --locked python scripts/smoke_verdict_model.py
```

Training uses committed evidence and needs no FRED or embedding requests. A
configured missing/incompatible artifact fails readiness. Leave the variable
empty to disable the model. See [evaluation limits and commands](docs/milestones/ms2/verdict-model.md).

## Train and enable the optional series selector

The committed pilot has 288 synthetic claims backed by real FRED observations:
192 train, 48 validation, 48 test. Splits hold together wording/date families.

```powershell
docker compose up -d rag_api
docker compose --profile training run --build --rm train
```

Then set `GROUNDING_MODEL_PATH=/app/artifacts/series-selector-v1/model.json` in
the root `.env` and run `docker compose up --build -d api web`. The model is mounted
read-only from `artifacts/`, never trained during app startup. A configured missing
or incompatible model fails readiness; it does not silently fall back to rules.
Leave the variable empty to run the rule baseline. For a local Python API, use
the absolute host path to `model.json` instead of the Docker path.

```powershell
uv run --project services/api --locked python -m antagonist_ml.evaluation.evaluate
uv run --project services/api --locked python scripts/smoke_calculations.py
```

See [the calculation/model report](docs/milestones/ms2/calculations-and-selector.md)
for measured results, limitations and exact reproduction commands.

Martin built metadata acquisition, cleaning, embeddings and Chroma search. Harel
requested this integration and expansion; Pam's runtime workstream and broader
milestone plans remain in the [project guide](docs/PROJECT_GUIDE.md) and
[tracker](docs/PROJECT_TRACKER.md). Local implementation does not imply team review,
a published deployment or completion of all MS2 tasks.
