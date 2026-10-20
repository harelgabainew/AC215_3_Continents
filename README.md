# The Antagonist: Evidence-Grounded Economic Claim Checking

The Antagonist is an AI application built for Harvard AC215 that helps users check
quantitative economic claims against official data. A user submits a claim in
plain language, and the system retrieves relevant economic indicators from the
Federal Reserve Economic Data (FRED) catalog, uses a trained model to rank candidate
series, and applies explicit rules to interpret the claim and verify its calculation.
The interface presents the verdict alongside source observations, calculations and
provenance so users can inspect the evidence behind the result. When the wording
or available evidence is insufficient, the system requests clarification or abstains.

This `milestone2` submission checkout contains the application, pinned data,
shared contracts and tests. It deliberately excludes `docs/`, `experiments/`
and `infra/`; links to those guides, training source, slides and evidence
refer to preserved development commit
`bab12026eec0f66d0c7c6e62e29a10aac621819f` rather than files in this checkout.
`packages/contracts/` remains here because the application requires it.

## Table of contents

- [Current capabilities and limits](#current-capabilities-and-limits)
- [Repository structure](#repository-structure)
- [Setup and installation](#setup-and-installation)
- [Testing and evaluation](#testing-and-evaluation)
- [Claim verification walkthrough](#claim-verification-walkthrough)
- [Architecture](#architecture)
- [Models and machine learning](#models-and-machine-learning)
- [Data and model versions](#data-and-model-versions)
- [Milestone 2 deliverables](#milestone-2-deliverables)
- [Milestone 3: future work and plan](#milestone-3-future-work-and-plan)

## Current capabilities and limits

The current application checks **one quantitative economic claim at a time** and
makes the evidence behind the result inspectable. Its searchable catalog contains
**1,000 FRED series**, covering measures such as unemployment, prices, employment,
GDP and interest rates. Exact series IDs offer broader coverage than the reviewed
plain-language names the system can interpret automatically.

### What you can check

| Type of claim | What the application checks |
|---|---|
| Direction | Whether a measure increased, decreased or stayed unchanged between exact observation periods |
| Levels and thresholds | Whether a recorded value matches a stated level or is above/below a threshold |
| Size of a change | Absolute changes, relative percentages or percentage-point changes, with appropriate units |
| Two economic measures | Reviewed cross-series comparisons, with compatible units or explicitly supported conversions |
| Changes over time | Reviewed year-over-year checks and complete calendar-year means for UNRATE, PAYEMS and CPIAUCSL |

These checks use explicit interpretation rules. Support for an operation does not
mean every wording, measure or combination is supported. Relative dates such as
"last month" use a reference date and time zone so the chosen periods are visible.

### What you can inspect

The live interface shows the verdict and explanation alongside the selected
series, exact source observations, units, calculation and provenance. You can
open the evidence details, explore the evidence map, and edit a claim to run a new
check. MiniLM helps rank candidate series; numerical verification determines the
result.

### Current boundaries

- **Unclear wording needs clarification.** Unrestricted paraphrases, causal claims
  and unreviewed qualifiers are not automatically accepted.
- **Missing data stays missing.** The system does not substitute a nearby date.
  Annual means require all 12 monthly observations, and relative percentage changes
  require a positive baseline.
- **Live data can change.** FRED observations may be revised. The application does
  not verify what was known at an original historical release date. Provider errors
  are reported separately from factual verdicts; see [Testing and evaluation](#testing-and-evaluation)
  for the latest live-data findings.
- **Some screens are demonstrations.** Discussion and screenshot inputs remain
  demos. Generated supporting/opposing cases and arbiter synthesis are not connected.
  The backend's generated examples catalog is also not yet available as a browsable
  frontend feature.

For the supported interpretation rules and date handling, see the
[verification flow](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/architecture/claim-verification-flow.md) and
[time context guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/grounding-time-context.md).

## Repository structure

```text
apps/web/           Canonical frontend, demo behavior and browser tests
services/api/       Analysis orchestration, FRED observations and verification
services/rag_api/   Ingestion, cleaning, chunking, Chroma client and reranking
services/agents/    Future agent scaffolding; outside the live path
packages/contracts/ Shared Python/JSON/TypeScript request and response definitions
ml/                 Shared grounding rules, period resolution and model exporter
configs/            Pinned metadata and reviewed interpretation settings
golden_dataset/    Team-authored claims, regression tests and recorded live results
tests/             Shared backend unit, contract, integration and end-to-end tests
scripts/            Explicit refresh, evaluation and smoke-test commands
artifacts/          Local generated model bundles and outputs; weights are ignored
data/               Local data/workspace directories; not the runtime Chroma volume
compose.yaml        Runtime pipeline and optional test containers
```

Python projects use `pyproject.toml` and `uv.lock`; the frontend uses npm and
`package-lock.json`. Backend tests are centralized; frontend tests stay with the
frontend. See the [test guide](tests/README.md).

The selected reranker's [containerized training project](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/TRAINING.md)
lives under `experiments/` in the preserved development source, with its own
locked environment and Dockerfile. It is excluded from this submission checkout.
Production code never imports experiments or golden answer specifications.
Exported inference files are restored into `artifacts/` and mounted read-only by RAG.

## Setup and installation

These instructions use Windows PowerShell commands. Before starting, install
Docker Desktop, which runs the frontend, backend and data services in containers
without requiring you to install their dependencies separately. You need internet
access to download container images and models, and to retrieve economic data
from FRED. Sign in to GitHub with an account that can access this repository and
its model release so you can download the trained model. The steps below also
explain how to obtain your own free FRED API key.

### 1. Open the project

Start Docker Desktop and make sure it uses **Linux containers**. The commands
below assume your PowerShell terminal is already in the project root, the folder
containing `compose.yaml`.

### 2. Get your FRED API key

1. Open the [FRED API-key page](https://fred.stlouisfed.org/docs/api/api_key.html).
2. Click **Request or view your API keys**.
3. Sign in or create a FRED account, then request a key for this application.
4. Copy your new key.

Create your local settings file:

```powershell
Copy-Item .env.example .env
```

If `.env` already exists, skip that command and edit the existing file.
Open `.env` in VS Code and replace the empty `FRED_API_KEY` value with your key:

```dotenv
FRED_API_KEY=paste_your_key_here
```

Save the file. Keep your key private and do not commit `.env` to GitHub.
No other API key is needed to run the application.

### 3. Download the model

Skip this step if `artifacts/series-reranker-v1/` already contains your model files.

1. Open the [model release](https://github.com/harelgabainew/AC215_3_Continents/releases/tag/series-reranker-v1)
   while signed in to GitHub.
2. Under **Assets**, download **series-reranker-v1.zip**.
3. Extract the ZIP into the project's **artifacts** folder. Create that folder
   if it does not exist.
4. Check that this file exists: `artifacts/series-reranker-v1/manifest.json`.
   The same folder should also contain `model.safetensors` and the tokenizer files.

Keep the extracted license and notice files alongside the model folder.
You do not need to train the model. Detailed download and checksum instructions
are in the [model setup guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).

### 4. Start the application

If the application is already running, stop it first with `docker compose down`.
This preserves the index volume while switching to the standalone Chroma service.
Then run:

```powershell
docker compose up --build -d --wait --wait-timeout 600
```

The first start can take several minutes to download dependencies and prepare the
search index. Later starts reuse the saved index.

Check the services:

```powershell
docker compose ps -a
```

You should see **chroma**, **rag_api**, **api** and **web** marked **healthy**.
The **ingest** job should show **Exited (0)**, which means it finished successfully.

To confirm the model loaded, open http://127.0.0.1:8001/ready in your browser.
Under `reranker`, look for `available: true` and `mode: active`.

### 5. Try your first claim

1. Open **http://127.0.0.1:5175**.
2. Choose **Single claim**.
3. Click **Load example**, then **Analyze claim**.
4. Review the verdict, source observations and calculation. Open **Evidence map**
   to see how the evidence connects to the claim.

If setup fails, see the [troubleshooting guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/infra/runbooks/troubleshooting.md).

**To stop the application:**

```powershell
docker compose down
```

This keeps your saved index and model cache for the next start.

<details>
<summary>Optional: run the automated live check</summary>

With the application running and `uv` installed:

```powershell
uv run --project services/api --locked python scripts/smoke_test.py
```

A successful run reports **13 comparisons, six amount claims and three abstentions**.
See the [test guide](tests/README.md) for the full testing instructions.

</details>

## Testing and evaluation

Tests check that the code behaves as intended, including when inputs or evidence
are invalid. Evaluation measures how often the application gets a claim right.
Passing software tests does not mean every user claim will be interpreted correctly.

### 1. Run the main software checks

With Docker Desktop running, use these commands from the project root:

```powershell
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm rag-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
```

| Check | What it tests |
|---|---|
| API | Claim interpretation, dates and units, FRED response handling, calculations, evidence guards, contracts, golden regressions and structured request logging |
| RAG | Cleaning, chunking, embedded/HTTP client selection, index reuse/resume, search responses, candidate ordering, fallback and structured logs |
| Model export | Packaging complete model files, validating hashes and refusing incomplete or conflicting exports |
| Frontend build | Shared-contract consistency, formatting, lint, TypeScript, 68 Node unit/render checks and production compilation |

These backend checks use controlled external responses. Chroma storage tests use
a real temporary database with a fake encoder; they do not download the production
embedding model. No live FRED key is supplied to the test containers, although
Compose still reads the root `.env` for configuration. Image builds may need
internet access. Docker can reuse previously successful build/check layers.

Two real-checkpoint RAG tests are optional and normally skipped unless their
model/evaluation inputs are explicitly supplied. Ordinary RAG test success is not
proof that the selected production weights ran.

### 2. Check the running application

After completing [Setup and installation](#setup-and-installation), run:

```powershell
uv run --project services/api --locked python scripts/smoke_test.py
```

This checks the actual frontend proxy, API, metadata retrieval, reranker-enabled
service and FRED observation path. It checks that returned observations agree
with the calculations and verdicts, plus expected abstentions. Success reports
**13 comparisons, six amount claims and three abstentions**. This requires the
running stack, internet access and your server-side FRED key.

### 3. Evaluate the golden claims

The golden set contains **174 team-authored claims**. To run just its offline
regression tests, using recorded real observations instead of live FRED requests:

```powershell
uv run --project services/api --locked python -m pytest golden_dataset/test_application.py -q
```

This command runs 182 tests, including the 174 claims and additional regression
checks. The API test suite above already includes these tests. The unresolved
outside-catalog cases deliberately assert the current abstention behavior;
passing those assertions does not count them as correct golden-label predictions.

To measure actual label agreement through the running application and real FRED,
run the live evaluator. It saves a new report rather than replacing old evidence:

```powershell
$report = "artifacts/golden-live-$(Get-Date -Format 'yyyyMMdd-HHmmss').json"
uv run --project services/api --locked python -m scripts.evaluate_golden --reference-date 2026-10-18 --output $report
```

The fixed reference date reproduces the original evaluation's time context;
it is not the date of the new run. The report includes correct-label counts,
abstentions, request errors and runtime identity. A zero exit code means execution
and integrity checks succeeded, not that every predicted label was correct.

The [October 18 live evaluation](golden_dataset/integration-report-2026-10-18.md)
recorded **163/174 exact label matches (93.68%)**, including **20/20** of the first
20 claims, with zero request errors. The remaining 11 outside-catalog claims
requested clarification rather than the expected `OUT_OF_SCOPE` label, and remain
failures in the score. This is a reused development set, not an independent
benchmark of arbitrary user claims.

### Latest command check: October 20, 2026

The software checks passed after the PR updates: 3,431 API tests; 87 RAG tests with two optional tests
skipped; six export tests; 68 frontend checks and the production build; 16 browser
workflows; one isolated browser/API check; seven training-environment tests; and
one explicitly enabled real-model CPU parity test. The separate golden regression
command passed all 182 tests; these are already included in the API suite.

The new full live evaluation completed all 174 claims but returned a nonzero exit
code: **159/174 correct (91.38%)**, with **four HTTP 503 errors** and the same
11 outside-catalog label mismatches. The first 20 still scored 20/20; there were
no wrong decided verdicts. The original sentences and runtime identity stayed
unchanged.

The four errors reproduced for S&P 500 and Dow Jones claims. Their initial FRED
responses supplied an October 18 realtime date; explicitly pinning the next request
to that date caused FRED to reject it because those series are unavailable in
ALFRED. The API correctly surfaced a dependency error rather than inventing a
verdict. A compatible observation-fetching strategy needs separate review; the
test commands and model ranking are not the cause. The historical 163/174 result
above remains a dated record, not a promise that today's live provider calls pass.

The PR #4/#5 integration was then validated on this machine with the real
standalone Chroma service and the selected MiniLM model: the existing 1,000-series,
1,288-chunk index was reused, all four runtime services became healthy, the
13-comparison/six-amount/three-abstention smoke passed, and an unmocked browser
analysis, evidence map and source drawer worked without page errors. Request IDs
were verified across API/RAG JSON logs. This does not resolve or reclassify the
separately recorded S&P/Dow realtime-date limitation above.

### Additional coverage

- **Browser workflows and visuals:** 16 desktop/mobile Chromium checks cover input,
  review, evidence map, editing, cancellation and demo behavior with controlled API
  responses. A separate check exercises the real browser, Nginx and analysis API
  together with synthetic external sources.
- **Training environment:** seven offline tests check frozen-data boundaries and
  safe output handling. These do not retrain the production model or measure its quality.
- **Real model parity:** an opt-in CPU test loads the selected weights and checks
  scores/order against recorded predictions. It is a consistency test, not a new accuracy benchmark.
- **CI security checks:** dependency auditing and a scan of the shipped frontend
  image run separately from the four main commands above.

Commands for these checks are in the [test guide](tests/README.md) and
[training guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/TRAINING.md).
Fresh human-written evaluation, broader language coverage and a controlled
chunking-quality comparison remain separate from passing the software tests.

## Claim verification walkthrough

With the application running, follow this workflow to check one economic claim
and inspect the evidence behind the result.

### 1. Enter a claim

Open **http://127.0.0.1:5175**, choose **Single claim**, and wait for
**Live analysis ready**. Paste this into the **Economic claim** field, or click
**Load example**:

```text
The U.S. unemployment rate increased from May 2024 to June 2024.
```

Use one claim with a clear measure and dates. You can leave the optional question
and source fields empty for this example.

### 2. Analyze it

Click **Analyze claim**. The backend finds relevant FRED series, interprets the
measure and dates, fetches the required observations, and checks the comparison.
The application then opens **Claims & evidence**.

### 3. Read the result

Under **Claim review**, inspect the verdict and its explanation. The example
resolves to **UNRATE**, the monthly U.S. unemployment rate. The recorded live run
returned:

| Observation | Value |
|---|---|
| May 2024 | 3.9% |
| June 2024 | 4.1% |
| Change | +0.2 percentage points |

Because `4.1 > 3.9`, that run returned **Supported**. These values come from the
[October 19 recorded response](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json);
FRED revisions can affect later requests. A different claim may be refuted or
receive an abstention when the interpretation or evidence is insufficient.

### 4. Inspect the evidence

Click the **Unemployment Rate** source row to open its details. Review the exact
observation dates, values, units, calculation and source provenance. Expand
**How the claim was interpreted** to check the selected measure, comparison,
reference date and time zone.

Switch to **Evidence map** to see how the submitted claim connects to its evidence
and calculation. The map visualizes the same analysis; it does not run another check.

### 5. Change the claim and check again

Click **Edit**, change **increased** to **decreased**, and click **Save claim**.
The application submits the revised wording for a new analysis. With the recorded
values above, the revised claim is **Refuted**. The previous result is replaced
only after the new request succeeds.

If the system asks for clarification, make the measure, dates or comparison more
specific and try again. Missing observations are not replaced by nearby dates.
For wording such as "last month," use **Reference date for a historical claim**
on the input screen when checking a claim made on an earlier date; otherwise,
relative periods use the submission date and browser time zone.

**Current workflow boundary:** single-claim checking and evidence inspection are
live. **Compare the cases** opens a perspectives view whose synthesis is not yet
connected. Discussion and screenshot inputs remain demos.

## Architecture

The frontend sends a claim to the analysis API. The API uses the RAG service to
find relevant FRED series, interprets the claim with explicit rules, and retrieves
the required official observations. It validates the evidence and calculates the
result before returning a verdict, explanation and supporting evidence to the user.

### Preparing the search index

The ingestion job reads the pinned FRED metadata catalog. It builds missing index
content and reuses a complete saved index on later starts.

```mermaid
flowchart LR
    Catalog["Pinned FRED metadata"] --> Check{"Saved index complete?"}
    Check -->|Yes| Ready["Index ready for search"]
    Check -->|No| Clean["Clean text and create sentence chunks"]
    Clean --> Embed["EmbeddingGemma creates embeddings"]
    Embed --> Store[("Chroma service: persistent index")]
    Store --> Ready
```

Chroma runs as a separate database service. It stores series descriptions,
metadata and embeddings, not numerical observation histories. Its files persist
in a Docker volume mounted at `/data`. Chroma starts first, ingestion connects
to it over HTTP, and RAG starts after ingestion finishes successfully.

### Checking a claim

```mermaid
flowchart TD
    User["User enters one claim"] --> Frontend["Frontend sends request"]
    Frontend --> API["Analysis API captures reference date and time zone"]
    API --> RAG["RAG: metadata search and MiniLM candidate reranking"]
    Chroma[("Chroma database service")] -->|Candidate metadata| RAG
    RAG --> Interpret["Rules resolve series, dates, operation and units"]
    Interpret --> Check{"Can the claim be checked?"}
    Check -->|No| Clarify["Abstain and explain what needs clarification"]
    Check -->|Yes| FRED["Fetch required observations from FRED"]
    FRED --> Verify["Validate evidence and perform the calculation"]
    Verify --> Result["Supported, refuted or evidence-based abstention"]
    Clarify --> Display["Frontend displays the result and available evidence"]
    Result --> Display
```

Reviewed metric recognition can also request exact-ID records from the index
when semantic search misses them. Exact-ID and reviewed-alias matches retain
priority. The API validates returned metadata before using a candidate.
If FRED or another required service fails, the application reports a service
error rather than treating the failure as a factual verdict.

### Components

| Component | Responsibility | Build definition | Local address |
|---|---|---|---|
| Frontend / Nginx | Display the interface and proxy analysis requests to the API | `apps/web/Dockerfile` | http://127.0.0.1:5175 |
| Analysis API | Interpret claims, fetch observations, validate evidence and calculate verdicts | `services/api/Dockerfile` | http://127.0.0.1:8002/docs |
| RAG service | Search Chroma over HTTP and rerank candidate series | `services/rag_api/Dockerfile` | http://127.0.0.1:8001/docs |
| Chroma database | Persist metadata chunks and embeddings; serve ingestion and RAG | `chromadb/chroma:1.5.9` image | Internal only: `http://chroma:8000` |
| Ingestion job | Prepare or reuse the persistent search index before RAG starts | Reuses the RAG image | No HTTP port |

The analysis API and RAG emit structured JSON logs with request IDs, timings and
outcomes. The API forwards `X-Request-ID` to RAG so a request can be traced across
services. Normal analysis logs use claim/query hashes rather than raw text, and
HTTP client URL logging is suppressed to protect the FRED key.

MiniLM ranks candidate series; it does not decide whether a claim is true.
Deterministic interpretation and verification rules govern the numerical verdict.
Model training runs separately from the application, and normal startup loads
existing weights without retraining.

See the [technical architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/architecture/current-technical-architecture.md)
for implementation details and the [verification flow](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/architecture/claim-verification-flow.md)
for a deeper walkthrough. Those dated guides may describe the earlier embedded
Chroma layout; the service boundaries and logging above include PRs #4 and #5.
Future agent workflows are outside the current single-claim path.

## Models and machine learning

The current system combines pretrained and fine-tuned neural models with a
**deterministic verification model**. Each component has a different responsibility:

| Component | What it does | How it is built |
|---|---|---|
| EmbeddingGemma | Converts claims and series descriptions into embeddings so Chroma can retrieve relevant metadata | Pretrained and frozen; not trained by this project |
| MiniLM cross-encoder | Reads a claim together with each candidate description and scores their relevance to improve ordering | Pretrained model fine-tuned by us on economic-series matching pairs |
| Deterministic interpretation and verification engine | Resolves the measure, dates, operation and units; validates FRED observations and calculates the verdict | Explicit rules and arithmetic; no learned weights |

### Our trained model: MiniLM

We fine-tuned the cross-encoder using **1,430 training queries**, each paired with
one correct series and four confusing alternatives: **7,150 pairs** in total.
Training ran for three epochs. During live analysis, the saved model runs on CPU
and reranks up to five candidates, while preserving exact-ID and reviewed-alias
priorities. Its relevance score does not determine whether the claim is true.

Ranking evaluation records both improvements and regressions; it is separate
from whole-application verdict accuracy. See the
[training guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/TRAINING.md) and
[ranking evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/reranker-active.md#ranking-recheck).

### Our deterministic model and its MS3 development

Today, explicit interpretation rules and numerical checks handle comparisons,
thresholds and supported changes using exact FRED observations. For example,
the engine can compare two unemployment rates and calculate their difference in
percentage points. It abstains when the interpretation or evidence is insufficient.
This is a rule-based model, not a trained time-series predictor.

In **MS3**, we plan to develop this analysis layer further with an
**Economic Relationship Engine (ERE)**: a time-series ML model trained on
historical FRED data to investigate relationships, lagged effects and forecasting.
The existing deterministic engine will provide an exact-checking foundation,
while the learned model adds statistical analysis. We will evaluate the new model
against a baseline and distinguish predictions and correlations from evidence of
causation. The modeling approach and final integration remain to be decided;
ERE is not implemented in the current application.

## Data and model versions

| Item | Versioning and storage |
|---|---|
| FRED metadata | Pinned 1,000-series snapshot in `configs/fred_catalog.json` |
| Interpretation rules | Reviewed settings in `configs/catalog.yaml` and `configs/metric_phrases.json` |
| Search index | 1,288 metadata chunks; catalog, chunk and encoder identities select the collection |
| Embedding model | Frozen EmbeddingGemma encoder with a pinned revision; not trained by this project |
| Trained reranker | `cross-encoder-16cd8f0835fdc919`; files validated against a hash manifest |
| Ranking policy | `preserve-rules-dollar-basis-v2`; exact IDs and reviewed rule matches retain priority |
| Analysis contract | `0.8.0`; extended interpretations disclosed in `verification_check` |
| Live observations | Required FRED points with acquisition and realtime provenance, not a frozen truth dataset |

Default Compose volumes are `the-antagonist_chroma`, mounted only by the Chroma
server at `/data`, for metadata/documents/embeddings, and
`the-antagonist_hf-cache` for model cache. Observation histories
are not stored in Chroma. Recorded regression observations are separate test
evidence and never an API fallback.

MiniLM is the only project-trained runtime model. `RERANKER_MODE=active` applies
its ordering; `shadow` records a comparison and `off` disables it. Reranking cannot
recover a candidate absent from retrieval. Training and export do not replace the
selected artifact automatically. See [model setup](ml/README.md),
[training](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/TRAINING.md), and
[ranking decisions](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/decisions/D22-active-reranking-and-model-retirement.md).

Metadata refresh is an explicit development operation, not a startup download:

```powershell
uv run --project services/api --locked --env-file .env python scripts/refresh_fred_catalog.py
uv run --project services/api --locked python scripts/generate_examples.py
docker compose up --build -d
```

A changed metadata fingerprint selects a separate collection; old collections
remain available and partial ingestion resumes. Review model compatibility after
a refresh. Generated examples have grounding labels, not assumed truth labels.

## Milestone 2 deliverables

This table links the actual implementation and recorded evidence. It does not
mark remaining team acceptance as complete.

| Deliverable | Files and evidence | Status |
|---|---|---|
| Environment setup | [Environment guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/engineering/environment-setup.md), [setup and installation](#setup-and-installation) | Documented |
| Running local instances | [Screenshot](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/running-instances.png), [raw output](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/instances.txt), [live readiness screenshot](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/rag-readiness.png) | Captured October 19; existing stack |
| Runtime Dockerfiles | [API](services/api/Dockerfile), [RAG and ingestion](services/rag_api/Dockerfile), [frontend](apps/web/Dockerfile) | Implemented |
| Python environments | [API pyproject](services/api/pyproject.toml) / [lock](services/api/uv.lock), [RAG pyproject](services/rag_api/pyproject.toml) / [lock](services/rag_api/uv.lock), [ML pyproject](ml/pyproject.toml) / [lock](ml/uv.lock) | Managed with uv |
| Frontend environment | [package.json](apps/web/package.json), [npm lockfile](apps/web/package-lock.json) | Managed with npm |
| Container orchestration | [compose.yaml](compose.yaml), [setup and installation](#setup-and-installation) | Chroma, RAG, API and frontend, plus the ingestion job |
| Training environment | [Dockerfile](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/Dockerfile), [pyproject](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/pyproject.toml), [uv lock](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/uv.lock), [training instructions](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/experiments/harel/semantic-grounding-2026-10/TRAINING.md), [exporter Dockerfile](ml/Dockerfile) | Separate job in the preserved development source; excluded from this checkout |
| Credentials | [Key creation steps](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/infra/runbooks/credentials.md), [.env.example](.env.example) | Runtime injection; no supplied keys |
| Claim, retrieved series and calculation | [Worked example and screenshots](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/README.md), [request](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/example-request.json), [response](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json), [logs](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/harel-2026-10-19/runtime-log-excerpt.txt) | Fresh live capture |
| Evaluation | [Golden integration report](golden_dataset/integration-report-2026-10-18.md), [test guide](tests/README.md) | Recorded tests and development-set results |
| DVC and Chroma recovery | [Snapshot pointer](data/index-backup.dvc), [recovery guide](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/infra/runbooks/restore.md), [recorded restore evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/evidence/dvc-restore-2026-10-19.json) | GCS snapshot and isolated restore verified October 19; server-mode recovery instructions updated by PR #4 |
| Chunking comparison | [Existing integration evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/chunked-retrieval-integration.md) | Controlled with/without-chunking experiment pending |
| Presentation | [Editable PowerPoint](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/presentation/antagonist-ms2.pptx), [speaker notes and rehearsal plan](https://github.com/harelgabainew/AC215_3_Continents/blob/bab12026eec0f66d0c7c6e62e29a10aac621819f/docs/milestones/ms2/presentation/README.md) | Assembled; team rehearsal and remaining-work update pending |

The instances screenshot renders actual Docker command output for readability;
it is not a Docker Desktop UI capture. The frontend screenshots use the real live
application without mocked responses. Final submitted-commit startup/reuse checks
and the `milestone2` branch/full-hash Canvas submission remain team tasks.

## Milestone 3: future work and plan

The next phase will extend single-claim checking toward multi-claim economic
arguments, while building a reproducible training and deployment workflow.
The proposed submission target is **November 12, 2026, at 10 PM ET**.

| Priority | Planned work |
|---|---|
| Core ML workflow | Develop an Economic Relationship Engine (ERE) for time-series relationships and forecasting; train on historical FRED data and evaluate against a baseline. Predictive relationships must not be presented as proof of causation. |
| Production infrastructure | Track experiments with W&B, automate preprocessing/training/evaluation with Vertex AI Pipelines or a documented equivalent, and deploy a tested prediction API through Cloud Run or Cloud Functions with logging and monitoring. |
| Application improvements | Add multi-claim argument parsing (JEV), verify claims independently with the FRED engine, and display results, time-series charts and uncertainty in the frontend. |
| Stretch work | Prototype evidence-grounded Supporting, Challenging and Judge agents. Advanced debate orchestration can continue into MS4. |

The planned sequence is **data preparation and baseline -> model training and
tracking -> deployment and integration -> testing, documentation and presentation**.
Datasets, model artifacts and configurations will be versioned so the team can
reproduce the workflow.

These are future plans, not current capabilities. The exact ERE modeling approach
remains open for discussion.
