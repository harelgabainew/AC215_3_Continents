# The Antagonist

Evidence-grounded checking of quantitative economic claims, built for Harvard
AC215. Submit a claim, inspect official observations, and follow the calculation
behind the verdict.

This `milestone2` submission branch contains the application, pinned data and
configuration, shared contracts, tests, and agent placeholders. It excludes
`docs/`, `experiments/` and `infra/`; links to those guides, evidence, slides and
training source use preserved development commit
`c9aa7511b56e0c6cb65b6905346ba9f5093bc61c`, not files in this branch's checkout.
`packages/contracts/` remains here because the application requires it.

The application combines FRED metadata retrieval, a project-trained MiniLM
candidate reranker, rule-based claim interpretation, and deterministic numerical
verification. **No LLM API key is required.** Candidate relevance is not a truth
probability; the verifier alone decides numerical verdicts.

## Milestone 2 deliverables

This table links the actual implementation and recorded evidence. It does not
mark remaining team acceptance as complete.

| Deliverable | Files and evidence | Status |
|---|---|---|
| Environment setup | [Environment guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/engineering/environment-setup.md), [quick start](#quick-start) | Documented |
| Running local instances | [Screenshot](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/running-instances.png), [raw output](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/instances.txt), [live readiness screenshot](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/rag-readiness.png) | Captured October 19; existing stack |
| Runtime Dockerfiles | [API](services/api/Dockerfile), [RAG and ingestion](services/rag_api/Dockerfile), [frontend](apps/web/Dockerfile) | Implemented |
| Python environments | [API pyproject](services/api/pyproject.toml) / [lock](services/api/uv.lock), [RAG pyproject](services/rag_api/pyproject.toml) / [lock](services/rag_api/uv.lock), [ML pyproject](ml/pyproject.toml) / [lock](ml/uv.lock) | Managed with uv |
| Frontend environment | [package.json](apps/web/package.json), [npm lockfile](apps/web/package-lock.json) | Managed with npm |
| Container orchestration | [compose.yaml](compose.yaml), [startup instructions](#quick-start) | Ingestion plus three runtime services |
| Training environment | [Dockerfile](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/Dockerfile), [pyproject](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/pyproject.toml), [uv lock](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/uv.lock), [training instructions](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/TRAINING.md), [exporter Dockerfile](ml/Dockerfile) | Separate job in the preserved development source; not required for startup |
| Credentials | [Key creation steps](#1-configure-credentials), [.env.example](.env.example) | Runtime injection; no supplied keys |
| Claim, retrieved series and calculation | [Worked example and screenshots](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/README.md), [request](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/example-request.json), [response](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json), [logs](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/runtime-log-excerpt.txt) | Recorded live capture, October 19 |
| Evaluation | [Golden integration report](golden_dataset/integration-report-2026-10-18.md), [test guide](tests/README.md) | Recorded tests and development-set results |
| DVC and Chroma recovery | [Snapshot pointer](data/index-backup.dvc), [setup and recovery](#dvc-backup-and-recovery), [restore evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/dvc-restore-2026-10-19.json) | Private GCS backup; independent download and isolated restore verified October 19 |
| Metadata chunking | [Policy](configs/chunking_policy.yaml), [recorded integration evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/chunked-retrieval-integration.md) | Sentence-boundary chunks, 120-word notes target and one-sentence overlap |
| Presentation | [Editable PowerPoint](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/presentation/antagonist-ms2.pptx), [speaker notes and rehearsal plan](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/presentation/README.md) | Assembled and linked from the preserved development commit |

The instances screenshot renders actual Docker command output for readability;
it is not a Docker Desktop UI capture. The frontend screenshots use the real live
application without mocked responses. These are dated records, not a fresh
acceptance run of every subsequent submission commit.

## Current capabilities and limits

- Exact-date observation comparisons across a pinned catalog of **1,000 FRED
  series**, with **3,000 generated executable examples**.
- Reviewed natural-language metric phrases and bounded comparisons, thresholds,
  rounded levels, amount changes, relative percentages, percentage points,
  year-over-year rates and cross-series checks. Language coverage is narrower
  than catalog coverage; arbitrary paraphrases are not supported.
- Complete calendar-year means for UNRATE, PAYEMS and CPIAUCSL. Relative dates
  use an explicit reference clock and time zone.
- A working **Single claim** interface with verdicts, observations, evidence map,
  calculations, interpreted readings and provenance.

Discussion and screenshot inputs remain explicit demos. Generated perspectives
and the support/refute/arbiter agents are not integrated backend capabilities.
The backend examples catalog is not yet connected to the frontend.

Missing exact observations, unsupported wording and ambiguous interpretations
abstain rather than invent evidence. Causal claims and historical first-release
claims remain unsupported. Units, seasonal adjustment and observation frequency
must match the interpreted claim. See the
[verification flow](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/architecture/claim-verification-flow.md) and
[time context guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/grounding-time-context.md).

## Architecture

```text
Pinned FRED metadata -> cleaning -> sentence chunks -> embeddings -> persistent Chroma

Frontend -> Analysis API -> metadata search + MiniLM candidate reranking
                        -> rule-based metrics, dates, operations and units
                        -> required exact FRED observations
                        -> validated deterministic calculation -> frontend
```

Reviewed metric recognition can supplement semantic results with real indexed
exact-ID records. Retrieval metadata and observation provenance are validated
before verification.

| Component | Build definition | Local endpoint |
|---|---|---|
| Frontend / Nginx | `apps/web/Dockerfile` | http://127.0.0.1:5175 |
| Analysis API | `services/api/Dockerfile` | http://127.0.0.1:8002/docs |
| Metadata search and reranker | `services/rag_api/Dockerfile` | http://127.0.0.1:8001/docs |
| Metadata ingestion job | Reuses the RAG image | No HTTP port |

Ingestion finishes before RAG starts. The frontend proxies analysis requests to
FastAPI. Training is a separate explicit job, not part of request handling or
normal startup. See the [technical architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/architecture/current-technical-architecture.md).

## Repository structure

```text
apps/web/           Canonical frontend, demo behavior and browser tests
services/api/       Analysis orchestration, FRED observations and verification
services/rag_api/   Ingestion, cleaning, chunking, Chroma search and reranking
services/agents/    Future agent scaffolding; outside the live path
packages/contracts/ Shared Python/JSON/TypeScript request and response definitions
ml/                 Shared grounding rules, period resolution and model exporter
configs/            Pinned metadata and reviewed interpretation settings
golden_dataset/    Team-authored claims, regression tests and recorded live results
tests/             Shared backend unit, contract, integration and end-to-end tests
scripts/            Explicit refresh, evaluation and smoke-test commands
artifacts/          Local generated model bundles and outputs; weights are ignored
data/               DVC snapshot pointer; downloaded backup contents are ignored
.dvc/               Shared GCS remote configuration; no credentials
compose.yaml        Runtime pipeline and optional test containers
```

Python projects use `pyproject.toml` and `uv.lock`; the frontend uses npm and
`package-lock.json`. Backend tests are centralized; frontend tests stay with the
frontend. See the [test guide](tests/README.md).

The selected reranker's [containerized training project](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/TRAINING.md)
is preserved at the linked development commit with its own locked environment
and Dockerfile. Run the optional `make train-reranker` and `make test-training`
targets in a separate development checkout, not this submission checkout.
The training CI job is intentionally skipped on `milestone2`.
Production code never imports experiments or golden answer specifications.
Exported inference files are restored into `artifacts/` and mounted read-only by RAG.

## Quick start

Run commands from the repository root. Prerequisites:

- Docker Desktop with Linux containers and Docker Compose.
- Internet access for image builds, embedding-model downloads and FRED requests.
- A FRED API key. GitHub CLI authentication with repository access is needed to
  download the private model release.
- `uv` for the managed host smoke/evaluation commands below. App startup itself
  runs in Docker and does not require host Node or Python environments.

### 1. Configure credentials

For a new checkout, copy the template, then edit `.env`:

```powershell
Copy-Item .env.example .env
```

Create your FRED key:

1. Open the [official FRED API-key page](https://fred.stlouisfed.org/docs/api/api_key.html).
2. Click **Request or view your API keys**, sign in or create an account, and
   complete the provider's verification.
3. Request a key for this application, complete the description and terms, and
   copy the issued key privately.
4. Edit the repository-root `.env` and set `FRED_API_KEY` to that key. Preserve an
   existing `.env` rather than replacing it.

| Variable | Purpose | Default |
|---|---|---|
| `FRED_API_KEY` | Live FRED observation requests; analysis API only | Required; no default |
| `RERANKER_MODE` | Candidate reranking: `active`, `shadow` or `off` | `active` |
| `RERANKER_MODEL_PATH` | Model directory inside the RAG container | `/app/artifacts/series-reranker-v1` |

Compose injects the FRED key at runtime, not during image builds. It is not sent
to ingestion, RAG or the browser. Keep `.env` untracked; never expose keys in
frontend variables, screenshots, expanded Compose output or shared logs. No LLM
provider key is needed. See the preserved
[credentials guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/infra/runbooks/credentials.md)
for model access and additional security details.

### 2. Restore the selected reranker

Download the private [series-reranker-v1 release](https://github.com/harelgabainew/AC215_3_Continents/releases/tag/series-reranker-v1)
and follow the **Download and restore** section of the
[checksum-verified handoff guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
Run its restore commands from the current checkout; its original branch narrative
is historical. The destination is `artifacts/series-reranker-v1/`.

Retraining is unnecessary to run the selected model. Missing or invalid weights
preserve ordinary retrieval with an explicit unavailable status; a healthy
service alone does not prove the trained model loaded.

### 3. Start and verify

```powershell
docker compose up --build -d
docker compose ps -a
```

First boot downloads the frozen embedding model and indexes the pinned catalog.
Wait for ingestion to finish with `Exited (0)` and all three runtime services to
become healthy. Subsequent starts reuse the completed index.

```powershell
Invoke-RestMethod http://127.0.0.1:8001/ready | ConvertTo-Json -Depth 6
uv run --project services/api --locked python scripts/smoke_test.py
```

RAG readiness should report `reranker.available: true` and `reranker.mode: active`.
The smoke test exercises the real frontend proxy, API, retrieval, FRED and verifier;
it requires network access and working server-side credentials.

Open **http://127.0.0.1:5175** and choose **Single claim** or **Load example**.
See the preserved [startup guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/infra/runbooks/startup.md)
and [troubleshooting guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/infra/runbooks/troubleshooting.md)
for operational details.

```powershell
docker compose logs --tail 100 ingest rag_api api web
docker compose down
```

Stopping retains named data volumes. Deleting volumes discards the saved index
and cache; it is not a routine shutdown step.

## Try a claim

```text
The U.S. unemployment rate increased from May 2024 to June 2024.
```

The result identifies UNRATE and the exact monthly observations, shows the change
in percentage points, and reports whether the observed direction supports the
claim. Inspect source dates, units and provenance in the review workspace.
Live observations can reflect FRED provider revisions.

The recorded October 19 response for this claim contains:

```text
Series:       UNRATE (Unemployment Rate)
May 2024:     3.9 Percent
June 2024:    4.1 Percent
Calculation:  4.1 - 3.9 = 0.2 percentage points
Verdict:      SUPPORTED
```

The [saved response](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json)
includes exact observation dates, provider provenance, the selected series and
model identity. This example is recorded evidence, not a fallback response.

Other supported examples:

```text
UNRATE increased by 0.2 percentage points from May 2024 to June 2024.
PAYEMS increased by 87000 jobs from May 2024 to June 2024.
GDPC1 increased from 2024-01-01 to 2024-04-01.
CPIAUCSL increased year over year in June 2024.
UNRATE annual average increased from 2023 to 2024.
```

These are executable claims, not assumed supported labels. Exact catalog IDs use
ISO observation dates; monthly series also accept full month names or YYYY-MM.
Quarterly dates select published quarterly observations, not aggregations.
Annual means require all 12 monthly points. Relative percentage changes require
a positive baseline. Missing observations never select a nearby date. A CPI index
level is not an inflation rate; payroll values in thousands require conversion
when a claim specifies jobs.

## Testing and evaluation

From the configured repository root:

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
```

Offline test containers mock external requests and receive no FRED key. Compose
still needs the root `.env` for interpolation. Image builds can require network
access. The web build checks contracts, formatting, lint, types, Node tests and
the production build. Browser workflow and isolated browser-to-API commands are
in the [test guide](tests/README.md).

Recorded golden regression, without live FRED access:

```powershell
uv run --project services/api --locked python -m pytest golden_dataset/test_application.py -q
```

Full live evaluation, with the stack running; choose a new output filename:

```powershell
uv run --project services/api --locked python -m scripts.evaluate_golden --reference-date 2026-10-18 --output golden_dataset/results/new-live-run.json
```

The October 18 integration recorded **163/174 exact golden-label matches (93.68%)**
through the real web proxy, API, RAG/MiniLM and FRED, including **20/20** of the
first 20 claims. There were zero request errors. The remaining 11 outside-catalog
claims requested clarification instead of the expected `OUT_OF_SCOPE` label;
they remain failures in the score.

This is **development regression performance on a reused team-authored dataset**,
not held-out accuracy. The integration report records 3,422 passing API tests,
68 frontend Node checks, 16 desktop/mobile browser checks, and additional live
browser validation. Counts describe that recorded run, not a new run on every
checkout. See the [integration report](golden_dataset/integration-report-2026-10-18.md),
[saved live responses](golden_dataset/results/integrated-live-2026-10-18.json),
and [earlier evaluation history](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/research/evaluation-report.md).

## Data and model versions

Raw data is the committed FRED metadata snapshot. Cleaning removes markup,
links and boilerplate from the notes; sentence chunks repeat each series'
metadata header. These cleaned documents and their embeddings live in Chroma,
not a separate cleaned-data file. Numerical observations are fetched from FRED
for each live analysis.

| Item | Versioning and storage |
|---|---|
| FRED metadata | Pinned 1,000-series snapshot in `configs/fred_catalog.json` |
| Interpretation rules | Reviewed settings in `configs/catalog.yaml` and `configs/metric_phrases.json` |
| Search index | 1,288 metadata chunks; catalog, chunk and encoder identities select the collection |
| Embedding model | Frozen `google/embeddinggemma-2`, revision `914f7f89142e33e77833254d9c9b90c3cef7303b`; not trained by this project |
| Trained reranker | `cross-encoder-16cd8f0835fdc919`; files validated against a hash manifest |
| Ranking policy | `preserve-rules-dollar-basis-v2`; exact IDs and reviewed rule matches retain priority |
| Analysis contract | `0.8.0`; extended interpretations disclosed in `verification_check` |
| Live observations | Required FRED points with acquisition and realtime provenance, not a frozen truth dataset |

Default Compose volumes are `the-antagonist_chroma` for metadata/documents/
embeddings and `the-antagonist_hf-cache` for model cache. Observation histories
are not stored in Chroma. Recorded regression observations are separate test
evidence and never an API fallback.

MiniLM is the only project-trained runtime model. `RERANKER_MODE=active` applies
its ordering; `shadow` records a comparison and `off` disables it. Reranking cannot
recover a candidate absent from retrieval. Training and export do not replace the
selected artifact automatically. See [model setup](ml/README.md),
[training](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/experiments/harel/semantic-grounding-2026-10/TRAINING.md), and
[ranking decisions](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/decisions/D22-active-reranking-and-model-retirement.md).

Metadata refresh is an explicit development operation, not a startup download:

```powershell
uv run --project services/api --locked --env-file .env python scripts/refresh_fred_catalog.py
uv run --project services/api --locked python scripts/generate_examples.py
docker compose up --build -d
```

A changed metadata fingerprint selects a separate collection; old collections
remain available and partial ingestion resumes. Review model compatibility after
a refresh. Generated examples have grounding labels, not assumed truth labels.

## DVC backup and recovery

The tracked [DVC configuration](.dvc/config) defines remote `gcs` at
`gs://dvc-the-antagonist/dvc`. The [snapshot pointer](data/index-backup.dvc)
versions a seven-file, 12,425,405-byte backup bundle: the complete Chroma directory
(SQLite and vector-index files) plus a provenance manifest. Actual backup files
are outside Git. The backup is separate from the live Docker volume and from the
catalog and policies needed by the application.

With `uv` and the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install#windows)
installed, run from the repository root in PowerShell:

```powershell
uv tool install "dvc[gs]==3.67.1"
gcloud auth application-default login
gcloud auth application-default set-quota-project ac215-508919
dvc pull -r gcs
dvc status --cloud -r gcs
```

Each teammate authenticates with their own Google account. The bucket owner
grants **Storage Object Viewer** for downloads or **Storage Object Admin** for
publishing. **Service Usage Consumer** on quota project `ac215-508919` may also
be required. Ordinary `gcloud auth login` alone does not configure DVC's
Application Default Credentials. Do not commit credentials or share
service-account keys.

`dvc pull` downloads `data/index-backup/`; it does **not** overwrite or restore
the live Docker database. Follow the preserved
[isolated-volume restore procedure](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/infra/runbooks/restore.md#restore-into-an-isolated-volume)
to copy the complete database into a new empty volume and verify readiness and
retrieval before deliberately switching the application to it. Encoder and
reranker weights are restored separately.

The [October 19 recovery record](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/dvc-restore-2026-10-19.json)
verified an independent GCS download, 1,000-series/1,288-chunk readiness,
SQLite integrity, exact-ID lookup and original/restored semantic-search parity,
without ingestion or document re-embedding. The original volume was unchanged.
That test used a warm encoder cache and an existing image; it was not full
cold-machine application acceptance.

Keep remote objects needed by older snapshot pointers. Do not casually run DVC
garbage collection or remove live Docker volumes.

## Documentation and milestone evidence

- [Documentation index](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/README.md): architecture, engineering and research.
- [Frontend guide](apps/web/README.md): development, demo boundaries and browser tests.
- [RAG guide](services/rag_api/README.md) and [API guide](services/api/README.md): service setup and behavior.
- [Contracts](packages/contracts/README.md): shared definitions and generation.
- [MS2 evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/README.md): training, handoff and runtime records.
- [Clean-checkout and training validation](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/evidence/harel-2026-10-18/training-containers.md): commands, results and acceptance limits.
- [Golden integration report](golden_dataset/integration-report-2026-10-18.md): current coverage and live evaluation.
- [MS2 completion plan](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/completion-plan-2026-10-18.md): dated responsibilities and remaining team/submission work.

Dated plans and release records preserve history; they do not establish that every
planned feature or acceptance step is complete. Publishing to `main` is separate
from freezing and submitting the `milestone2` branch.

## Submission checks

The submission branch is `milestone2`. After the final changes, verify startup,
a live claim and index reuse on restart, review the latest CI results, and
capture the full commit hash:

```powershell
git rev-parse HEAD
```

Submit the branch and full hash on Canvas by **Tuesday, October 20, 2026,
10 PM ET**. The team presentation is **Thursday, October 22, 9 AM ET**.

At pre-documentation commit `0cff32be69f75c90df47110c78a37dfb8acb4943`,
the [recorded CI run](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/39311434910)
passed offline, frontend-browser and frontend-integration jobs; the shipped
Nginx image security scan failed. This README update does not resolve that
image-scan failure or replace final submitted-commit validation.

## Contributors

Martin implemented FRED metadata acquisition, cleaning, embeddings and Chroma
search, recorded runtime/model-handoff validation, and configured and verified
the shared DVC/GCS backup and isolated database recovery. Harel's work includes
claim grounding, deterministic verification, reranker research/integration,
frontend integration, evaluation and reproducible training/runtime packaging.
The [project guide](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/PROJECT_GUIDE.md) and [tracker](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/PROJECT_TRACKER.md)
retain the team's dated ownership and planning records, including Pam's workstream.
They distinguish planned responsibilities from completed evidence.
