# The Antagonist: Evidence-Grounded Economic Claim Checking

The Antagonist helps people examine economic arguments without the noise of a
comment section. Paste one person's claim or a discussion: the application
separates factual statements from opinions, checks supported calculations against
Federal Reserve Economic Data (FRED), and explains the evidence on each side.
It is a Harvard AC215 project by Harel Gabai, Martin Mayer and Pyone Pwint Pamela
Fahim-Hlaing.

**[Open the app](https://the-antagonist-513806.web.app)** ·
**[MS4 presentation — PowerPoint](docs/milestones/ms4/presentation/ms4-submission-v1.pptx)** ·
[Presentation notes](docs/milestones/ms4/presentation/README.md) ·
[Documentation](docs/README.md)

The hosted app requires an allowlisted Google account. For local use, follow
[Setup and installation](#setup-and-installation).

## Table of contents

- [Milestone 4 submission](#milestone-4-submission)
- [Current capabilities and limits](#current-capabilities-and-limits)
- [Setup and installation](#setup-and-installation)
- [Claim verification walkthrough](#claim-verification-walkthrough)
- [Architecture](#architecture)
- [Repository structure](#repository-structure)
- [Models and machine learning](#models-and-machine-learning)
- [Testing and evaluation](#testing-and-evaluation)
- [Cloud deployment](#cloud-deployment)
- [Data and model versions](#data-and-model-versions)
- [Milestone history](#milestone-history)

## Milestone 4 submission

The MS4 version connects Claim and Discussion input, live processing, independent
fact checks, optional recovery, ERE statistical context and evidence-grounded
reports. It includes the team's latest UI/progress updates and reranker release
automation. Use the `milestone4` branch for the submission package.

| Material | Link |
| --- | --- |
| Presentation | **[Download the MS4 PowerPoint](docs/milestones/ms4/presentation/ms4-submission-v1.pptx)** |
| Speaker notes and screenshot provenance | [Presentation and rehearsal guide](docs/milestones/ms4/presentation/README.md) |
| Application design, flows and API map | [Application design](docs/milestones/ms4/application-design/README.md) |
| Latest integration review and tests | [December 3 synchronization review](docs/milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md) |
| Deployed release and real-provider evidence | [December 1 release record](docs/milestones/ms4/documents/RELEASE_RECORD.md) |
| Plans, implementation reports and audit | [MS4 document index](docs/milestones/ms4/README.md) |

**Status checked December 3, 2026:** the cloud RAG service is ready with an
available **active** reranker. The full local MS4 profile deliberately uses
**shadow** mode. [The read-only cloud check](docs/milestones/ms4/presentation/screens/README.md#separate-current-cloud-check)
is separate from the December 1 hosted Claim/Discussion runs. Slides were
refreshed with the current interface and test evidence; older measurements keep
their original dates. Publishing this branch does not submit it to Canvas.

## Current capabilities and limits

| Workflow | What the user gets |
| --- | --- |
| **Claim** | One person's argument, up to six extracted statements, independent numerical checks, relationship context and a short cited assessment |
| **Discussion** | Pasted contributions, up to five sources, source-owned checks, stance/content/tone classification, supporting and opposing cases, and an arbiter comparison |
| **Evidence** | Exact series, observation dates, values, units, calculations and provenance, with details available from each check |
| **Recovery** | One optional clarification/recovery round after evidence; unchanged checks remain available, and unresolved parts stay explicit |
| **Statistical context** | Eligible passed factual gates can receive an ERE dynamic regression with up to three source-derived predictors, its equation, fitted window and diagnostics |

Supported numerical operations include direction and level comparisons,
thresholds, absolute/percentage/percentage-point changes, reviewed cross-series
comparisons, year-over-year changes, supported annual means, and highest/lowest
checks across a complete interval. The searchable metadata catalog contains
1,000 FRED series. An implemented operation does not guarantee that every wording
can be grounded correctly.

Discussion preserves each participant's original text. When no main post or title
is supplied, a suggested topic can organize the comparison; it is not attributed
to a participant or used to invent missing factual context. Stance and tone are
separate: an inflammatory comment may still contain a checkable fact.

Key limits:

- Missing context, unsupported calculations, missing observations and provider
  errors are different outcomes. None is silently converted into a factual verdict.
- Two supported facts do not prove an asserted “therefore.” A failed factual
  prerequisite blocks eligible relationship modeling without erasing other checks.
- ERE describes the fitted history. Selection and signed model estimates are not
  proof of causality, a correlation coefficient or validated forecasting accuracy.
- Reranker scores measure relevance, not truth. Reranking cannot recover a series
  absent from the candidate set.
- FRED can revise observations. Results retain acquisition/vintage provenance;
  they do not automatically establish what was known at the original release date.
- Classification and generated explanations can be wrong. Independent semantic
  evaluation, held-out ERE evaluation and broader latency measurements remain open.

## Setup and installation

The full local profile runs the frontend, API, RAG, Chroma, ingestion, ERE and
both durable workers. These instructions use **Windows PowerShell** from the
repository root. The [environment guide](docs/engineering/environment-setup.md)
and [startup runbook](infra/runbooks/startup.md) cover other environments and
the underlying Compose commands.

### 1. Install prerequisites

- Docker Desktop, running Linux containers.
- GitHub access to this repository and its model release.
- Google Cloud CLI and an account authorized for the chosen Vertex AI project.
- `just`, for the supplied startup recipes:

```powershell
winget install --id Casey.Just --exact --source winget --scope user
```

Reopen the terminal after installation. Python/Node application dependencies run
inside containers; local development tools and test prerequisites are documented
in the component guides. Internet access is required for image/model downloads
and live Jev, FRED and Vertex requests.

### 2. Configure backend credentials

If `.env` does not already exist:

```powershell
Copy-Item .env.example .env
```

Obtain a [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html) and a
Jev key from [Typesafe](https://console.typesafe.ai), then edit `.env`:

```dotenv
FRED_API_KEY=paste_your_fred_key_here
JEV_API_KEY=paste_your_jev_key_here
```

**Jev and Vertex are separate providers.** Jev uses `JEV_API_KEY` for extraction
and structured interpretation. Reports and supported recovery proposals use
Vertex AI with Google Application Default Credentials (ADC):

```powershell
gcloud auth application-default login
```

Configure the authorized project, model and your actual absolute ADC path:

```dotenv
DISCUSSION_VERTEX_PROJECT=your-authorized-project-id
DISCUSSION_VERTEX_LOCATION=global
DISCUSSION_GENERATION_MODEL=gemini-3.8-flash
DISCUSSION_ADC_PATH=C:/Users/your-user/AppData/Roaming/gcloud/application_default_credentials.json
```

The model must be available in that project/location. `gcloud auth login` alone
does not create ADC. The workers mount the ADC file read-only; neither credentials
nor `.env` belong in Git, images or browser variables. Per-job and daily limits
are enabled by default. See [credentials](infra/runbooks/credentials.md) and
[Discussion operations](infra/runbooks/discussion.md).

### 3. Restore the local reranker

Skip this step if the complete model is already in `artifacts/series-reranker-v1/`.

1. Open the [model release](https://github.com/harelgabainew/AC215_3_Continents/releases/tag/series-reranker-v1).
2. Download `series-reranker-v1.zip` and extract it under `artifacts/`.
3. Verify that `artifacts/series-reranker-v1/manifest.json`, `model.safetensors`
   and the tokenizer files exist; retain the accompanying license and notices.

No training is required for local startup. Follow the
[download and checksum guide](docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell)
for the released local artifact. Cloud RAG separately loads its promoted release
at startup; the local ZIP and current cloud checkpoint need not be identical.

### 4. Start the full application

After the one-time setup:

```powershell
just ms4-up
just ms4-status
```

Open **http://127.0.0.1:5175**. The first start can take several minutes to build
images, download the encoder and prepare the metadata index.

| Service | Address / expected state |
| --- | --- |
| Frontend | http://127.0.0.1:5175 — healthy |
| API / OpenAPI | http://127.0.0.1:8002/docs — healthy |
| RAG | http://127.0.0.1:8001/ready — reranker available, mode `shadow` |
| Chroma and ERE | Internal services, healthy |
| Discussion worker | Healthy |
| Claim preparation worker | Running; no heartbeat healthcheck |
| Ingestion | Exited with code 0 |

The full recipe applies the required Compose overlays and matching feature flags.
Plain `docker compose up` / `just up` starts only the scoped base stack.
Container readiness alone does not prove a successful live analysis. For
configuration checks, expected capabilities and troubleshooting, use the
[startup runbook](infra/runbooks/startup.md).

<a id="optional-shorter-commands-with-just"></a>
### Common commands

| Command | Purpose |
| --- | --- |
| `just ms4-up` | Build and start the complete local application |
| `just ms4-status` | Show service state and the ingestion result |
| `just ms4-logs` | Read recent application logs |
| `just ms4-down` | Stop the full application and retain saved volumes |
| `just --dry-run ms4-up` | Inspect the underlying commands |
| `just check-ms4-compose` | Check the full configuration without provider calls; requires uv |

Stopping retains saved jobs, index data and model caches. Avoid `--volumes` when
preserving these records. Local startup does not deploy the hosted application.

<a id="optional-enable-statistical-context"></a>
### Statistical context

`just ms4-up` already enables ERE v3 on the API, both workers and ERE service.
It fetches historical FRED data and fits eligible source-derived relationships;
no frozen report bundle is needed for this profile. It requires passed factual
gates, compatible series and sufficient complete history. ERE failure never
reverses completed factual results. The [ERE guide](services/ere/README.md)
documents the v3 route and legacy v1/v2 modes.

## Claim verification walkthrough

1. Open **Claim**, click **Load example**, or paste:

   > Personal consumption expenditures fell by more than 10 percent from March
   > 2020 to April 2020; therefore, industrial production fell from March 2020 to
   > April 2020.

2. Click **Analyze claim**. **Claims & evidence** shows processing progress and
   independent results as they become available.
3. Use **View evidence** to inspect the selected series, dates, units and
   calculation. Review the relationship gate and **Statistical context** separately.
4. If a check remains unresolved, use the optional recovery action or continue
   with the available evidence. Completed unchanged checks are preserved.
5. Open **View assessment** for the concise Claim conclusion. Editing the original
   argument starts a new analysis rather than silently reusing stale results.

For **Discussion**, paste the contributions or load the discussion example,
then analyze. Each eligible source uses the same verification engine.
**Perspectives** presents the arbiter and supporting/opposing cases, with
expandable evidence and source attribution.

The [refreshed screenshots](docs/milestones/ms4/presentation/screens/README.md)
show the current frontend replaying real December 1 results. They are dated
examples, not a guarantee that every input or current provider request succeeds.

## Architecture

Claim and Discussion have separate durable resources and share the same
per-source verification engine. The API and workers preserve completed results,
track revisions and expose progress through polling.

```mermaid
flowchart TD
    Claim["Claim: one person's argument"] --> Session["Durable Claim session"]
    Discussion["Discussion: pasted contributions"] --> Sources["Preserve sources; establish comparison topic; classify stance and content"]
    Session --> Extract
    Sources --> Extract
    subgraph Shared["Shared verification for each eligible source"]
        Extract["Jev: statements, context and asserted links"] --> RAG["Retrieve FRED metadata; guarded reranking"]
        RAG --> Compile["Jev selections; typed measure, dates and calculation"]
        Compile --> Facts["Fetch exact FRED observations; deterministic factual checks"]
        Facts --> Gate["Separate relationship factual gates"]
        Gate -->|Passed and eligible| ERE["Optional ERE historical fit and diagnostics"]
    end
    Facts --> Evidence["Claims and evidence; completed and unresolved results"]
    Gate --> Evidence
    ERE --> Evidence
    Evidence --> Recovery{"Optional recovery requested?"}
    Recovery -->|One round for unresolved work| Compile
    Recovery -->|Continue with available evidence| Reports{"Output for this workflow"}
    Reports -->|Claim| Assessment["Cited Claim assessment"]
    Reports -->|Discussion| Cases["Supporting and opposing cases from shared evidence"]
    Cases --> Arbiter["Arbiter compares both cases and their evidence"]
```

Ingestion cleans and chunks the pinned FRED metadata, embeds it with
EmbeddingGemma and stores it in persistent Chroma. A complete index is reused.
Chroma stores metadata and embeddings; numerical observations come from FRED.

Locally, Nginx proxies requests to the API and workers use SQLite. The hosted
application uses Firebase Hosting/Auth, Cloud Run services and private workers,
Firestore, Cloud Tasks and a private Chroma VM. Structured logs carry request
IDs, timing and model outcomes; completed facts remain distinct from generated prose.

See the [technical architecture](docs/architecture/current-technical-architecture.md),
[Claim flow](docs/architecture/claim-verification-flow.md),
[Discussion flow](docs/architecture/discussion-verification-flow.md) and
[shared contracts](packages/contracts/README.md) for implementation details.

## Repository structure

```text
apps/web/            Frontend, evidence/reports UI and browser tests
apps/pulumi/         Firebase Hosting deployment
services/api/        Claim/Discussion API, durable workers, verification and agents
services/rag_api/    Metadata ingestion, Chroma retrieval and trained reranker
services/ere/        ERE v1/v2/v3 service and bundle pipeline
services/*/pulumi/   Component infrastructure programs
packages/contracts/ Shared Python models, JSON schemas and frontend types
ml/                 Jev interpretation, typed compilation, ERE fitting and export
configs/            Pinned catalog, chunking policy and reviewed metric settings
tests/              Backend, contracts, integration and regression checks
golden_dataset/     Team-authored development cases and historical evaluations
experiments/        Isolated research and reranker training/pipeline project
scripts/            Explicit evaluation, integrity and operational commands
infra/              Runbooks, recovery and CI bootstrap
docs/               Architecture, decisions, milestone deliverables and evidence
artifacts/          Local generated outputs and restored model bundles
data/               Versioned data metadata and local workspaces
compose*.yaml       Base containers and optional/full-workflow overlays
```

Python components use their own `pyproject.toml` and `uv.lock`; there is no root
Python installation. Frontend and Pulumi programs use npm locks. Production code
does not import experiments or golden answers. `services/agents/` is historical
scaffolding; the live report agents are implemented under `services/api/`.

## Models and machine learning

| Component | Responsibility | Boundary |
| --- | --- | --- |
| EmbeddingGemma | Embed queries and metadata for candidate retrieval | Pretrained, frozen encoder |
| MiniLM cross-encoder | Rank candidate series by relevance | Project-trained; protected exact IDs/aliases retain priority |
| Jev | Extract statements and select structured interpretations | Hosted model using its separate API key; not observed economic evidence |
| Typed compiler and verifier | Validate meanings, periods and units; calculate results | Deterministic logic, not a learned truth score |
| ERE v3 | Fit eligible source-derived predictors against a target over historical observations | In-sample dynamic regression; legacy frozen/pairwise readers remain |
| Vertex report/recovery models | Propose supported repairs and explain authoritative evidence | Generated proposals/reports cannot replace numerical receipts |

The reranker training pipeline performs guarded training runs, comparison and an
MRR@5 gate, then publishes a release for RAG startup loading. Training is separate
from normal application startup. See the [Vertex training project](experiments/pam/reranker-vertex-ai/README.md),
[original local training guide](experiments/harel/semantic-grounding-2026-10/TRAINING.md),
[RAG release loading](services/rag_api/README.md#reranker-releases-from-cloud-storage)
and [ERE model guide](services/ere/README.md).

## Testing and evaluation

Full [Tests CI](.github/workflows/test.yml) runs on every branch/tag push;
pull requests select the affected areas. It checks backend behavior, frontend
quality and browser regressions, container integration, security, data integrity
and seven Pulumi programs. Backend line coverage must be at least **50%**.

The [December 3 validation](docs/milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md)
recorded **93.24% backend line coverage** at code baseline `6da5ba2`.
The [slide-refresh commit's full CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/47142405616)
also passed. These are dated engineering results, not model-accuracy scores.

### Linting, test lanes and coverage

| Command | Scope |
| --- | --- |
| `just test` | Six offline backend lanes and the frontend Docker build/checks |
| `just lint` | Python lint using the pinned ruff version |
| `just test-lanes` | Check that each backend test belongs to exactly one lane |
| `just test-infra` | Seven Pulumi program tests, without cloud credentials |
| `just check-all` | Lint, lane/config checks, backend/frontend build checks and Pulumi tests |
| `python scripts/check_data_integrity.py` | Validate the tracked data manifest and DVC pointers |
| `just smoke` | Exercise the running application with real Jev/RAG/FRED calls; requires uv and credentials |

Use [tests/README.md](tests/README.md) for browser, production HTTP integration,
security and coverage commands beyond these shortcuts. Test containers use
controlled external responses; explicit real-checkpoint and live-provider tests
are separate opt-ins. A passing fixture or health endpoint does not demonstrate
general model quality or a successful authenticated user workflow.

<a id="latest-command-check-october-20-2026"></a>
### Historical evaluation

The reused 174-claim development set recorded **163/174 (93.68%)** on October 18
and **159/174 (91.38%)**, including four HTTP 503 errors, on October 20. These
predate the current Jev/Discussion workflow and are not its accuracy score.
The [October 18 report](golden_dataset/integration-report-2026-10-18.md) and
[preserved October 20 account](https://github.com/harelgabainew/AC215_3_Continents/blob/1ad429cb1f6f0409ff2c4982a8c3814f6a27ea16/README.md#historical-command-check-october-20-2026)
retain the original results and limitations. Independent semantic acceptance
remains separate from the regression suites.

## Cloud deployment

### How to deploy the service

Each component has a Pulumi stack. Follow its configuration instructions and run
`npm ci` and `pulumi up` from that directory when deployment is authorized:

1. [Data: Chroma VM, network and ingestion](services/data/pulumi/README.md)
2. [RAG](services/rag_api/pulumi/README.md)
3. [ERE service and pipeline](services/ere/pulumi/README.md)
4. [Firebase sign-in](services/auth/pulumi/README.md)
5. [API and private workers](services/api/pulumi/README.md#deploy)
6. [Web application](apps/pulumi/README.md)

### Continuous deployment

Pushes to `main` trigger the affected deployment workflows. Each waits for full
Tests success on that exact, current-main commit before applying Pulumi; a PR
run is not a substitute. Matching API, worker and frontend flags are required.
Documentation-only changes do not deploy, and pushing `milestone4` does not
deploy to the shared cloud.

<details>
<summary>Deployment workflows, triggers and smoke-check boundaries</summary>

| Workflow | Deploys | Triggered by changes in | Smoke checks |
| --- | --- | --- | --- |
| [deploy-data.yml](.github/workflows/deploy-data.yml) | data stack, runs the ingest job, then the RAG stack | `services/data/pulumi`, RAG image sources (`services/rag_api` code, lock, Dockerfile), catalog/chunking configs | `rag` |
| [deploy-rag.yml](.github/workflows/deploy-rag.yml) | RAG stack | `services/rag_api/pulumi` | `rag` |
| [deploy-api.yml](.github/workflows/deploy-api.yml) | API stack | `services/api`, `packages/contracts` (Python), `ml` (Python), `configs` | `api`, `web` |
| [deploy-ere.yml](.github/workflows/deploy-ere.yml) | ERE pipeline and service | `services/ere`, `ml`, `packages/contracts` (Python), `configs` | `ere` |
| [deploy-auth.yml](.github/workflows/deploy-auth.yml) | auth stack, then the API stack (allowlist) | `services/auth/pulumi` | `api` |
| [deploy-web.yml](.github/workflows/deploy-web.yml) | web app on Firebase Hosting | `apps/web`, `apps/pulumi`, `packages/contracts/schemas` | `web`, `api` |

In `deploy-data.yml` a `changes` job decides whether the ingest job runs. The job
is idempotent, but a no-op run still costs about two minutes, so a push runs it only
when a file that decides the index changed since the previous commit
(`configs/chunking_policy.yaml`, `configs/fred_catalog.json`,
`services/rag_api/{chroma_store,chunking,cleaning,catalog,ingest}.py`, `pyproject.toml`
or `uv.lock`). A code-only change elsewhere (for example `api.py`) still rebuilds and
redeploys the image and the RAG stack but skips ingest. `configs/catalog.yaml` feeds
only query-time aliases, so it does not trigger ingest. A push with no usable previous
commit runs it; a manual run runs it only when the `ingest` input is true. Bump
`document_version` in `configs/chunking_policy.yaml` when a cleaning or chunking rule
changes: the index identity does not see code changes, so without the bump the old
index is reused. If a run that needed ingest fails before it, start the workflow
manually with `ingest` set to true.

The RAG image build keeps a registry cache (`rag:buildcache`), and the Dockerfile
downloads the embedding model in a stage that only the modules `prefetch_model.py`
imports invalidate, so a typical code-only deploy rebuilds a few small layers.

All six workflows call [_pulumi-up.yml](.github/workflows/_pulumi-up.yml). It
authenticates to Google Cloud through Workload Identity Federation, so no
service account key is stored. It then runs the stack's Pulumi program tests
(`npm run --if-present test`) before `pulumi up` on the `dev` stack, so a failing
test stops the deploy. Each stack deploys one run at a time; a second
run waits for the first to finish.

Each workflow ends with a `smoke` job that calls
[_post-deploy-smoke.yml](.github/workflows/_post-deploy-smoke.yml), which runs
[scripts/post_deploy_smoke.py](scripts/post_deploy_smoke.py) (standard library only)
against the deployed `dev` services for the checks in the last column:

- `web`: the home page serves HTML and `/app-config.json` matches the API URL and has Firebase settings.
- `api`: `/api/v1/health` responds, `/api/v1/examples` is rejected without a token and with an invalid one, and the CORS preflight allows the web origin.
- `rag` and `ere`: `/ready` (RAG) or `/api/v1/health` (ERE) succeeds with a Google ID token for the deploy service account and is rejected without one. ERE is skipped when no ERE bundle has been promoted.

Calls to the API that need a signed-in user are not covered, because CI cannot get
a Firebase token for an allowlisted Google user. The `rag` and `ere` checks need a
token that only `main` can obtain. Run the manual
[post-deploy-smoke.yml](.github/workflows/post-deploy-smoke.yml) workflow from
`main` to check all four services without deploying.

The workflows run with the identity the [CI bootstrap stack](infra/ci/pulumi/README.md)
creates. Deploy that stack once by hand. It sets up the GitHub variables
`GCP_WORKLOAD_IDENTITY_PROVIDER` and `GCP_DEPLOY_SERVICE_ACCOUNT`, and it expects
a `PULUMI_ACCESS_TOKEN` repository secret. Only `main` can deploy. To redeploy
a stack without a code change, run its workflow from the Actions tab on `main`.

Stack configuration is read from the committed `Pulumi.dev.yaml` files, so
commit a configuration change before CI deploys it. A value set only locally
with `pulumi config set` is reverted by the next CI deploy.

</details>

### How to run the ML pipelines

- [ERE bundle pipeline: deploy, run and promote](services/ere/pulumi/README.md#deploy-and-promote).
- [Reranker training pipeline: deploy and run](experiments/pam/reranker-vertex-ai/README.md#deploy-and-run).

### How to access the API

Local OpenAPI documentation is at **http://127.0.0.1:8002/docs**. The hosted API
uses Firebase ID tokens from allowlisted users; its health endpoint is public.
Claim sessions use `/api/v1/preparations`; Discussion jobs use
`/api/v1/discussions`; the original single-argument `/api/v1/analyze` remains
available. Discussion is not submitted to `/analyze`.

Use the [API guide](services/api/README.md) for exact payloads, revisions,
idempotency and error contracts, and the [auth helper](services/auth/pulumi/README.md)
for an authenticated local API review. API `/ready` makes a small real provider
check and can incur usage; it is different from process liveness.

## Data and model versions

| Artifact | Source of identity |
| --- | --- |
| FRED catalog and chunk policy | [configs](configs/README.md), pinned catalog and document version |
| Search index | Catalog, document and encoder fingerprints; persistent Chroma volume |
| Local reranker | `artifacts/series-reranker-v1/manifest.json` and its validated file hashes |
| Cloud reranker | Promoted release manifest and RAG `/ready` model/release identity |
| API contracts | [Shared models and schema exports](packages/contracts/README.md) |
| ERE receipts | Versioned fit/report envelopes, input series, transforms, sample and acquisition provenance |
| FRED observations | Exact requested periods and retrieval/vintage metadata; never a golden-answer fallback |

`active` reranking applies the guarded order, `shadow` computes/logs a comparison
while retaining the original order, and `off` disables it. The December 3 cloud
check loaded `cross-encoder-c870529a20a52977`; this is a dated runtime identity,
not a claim that a later release must use the same checkpoint.

Metadata refresh, model promotion and DVC recovery are explicit operations.
They do not happen merely because the README changes. Use the
[data inventory](docs/data-inventory.md), [data guide](data/README.md),
[model/export guide](ml/README.md) and [restore runbook](infra/runbooks/restore.md).

## Milestone history

Earlier results, authorship, plans and audits remain in their dated records.
The [pre-organization README](https://github.com/harelgabainew/AC215_3_Continents/blob/1ad429cb1f6f0409ff2c4982a8c3814f6a27ea16/README.md)
preserves the complete previous narrative, including intermediate “not yet
deployed” statuses. Those checkpoints do not describe the current release.

### Milestone 3 deliverables

[MS3 index](docs/milestones/ms3/README.md): Jev argument extraction, per-claim
verification, the original frozen ERE diagnostic, cloud infrastructure, Vertex
training/pipelines and W&B evidence. The
[November 11 cloud record](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
and [November 12 training record](docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md)
retain their original execution scope.

### Milestone 2 deliverables

[MS2 index](docs/milestones/ms2/README.md): the initial containerized application,
data/retrieval pipeline, numerical checks, development evaluation and
[presentation](docs/milestones/ms2/presentation/README.md).

### Milestone 3: plan and remaining work

The [MS3 plan](docs/milestones/ms3/PLAN_ms3_v2.md) and
[Harel's completed audit](docs/milestones/ms3/audit/README.md) remain pinned
historical records. Current MS4 scope is in the
[execution plan](docs/milestones/ms4/documents/MS4_EXECUTION_PLAN.md) and its
implementation reports. See the [team map](docs/team/README.md),
[contributing guide](CONTRIBUTING.md) and [documentation map](docs/README.md)
for ownership and working conventions.
