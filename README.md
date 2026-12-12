# The Antagonist: Evidence-Grounded Economic Claim Checking

**December 12 final-submission QA (local candidate):** [requirements review, fresh tests, security refresh and remaining submission work](docs/milestones/ms5/FINAL_QA_2026-12-12.md).
The AI-economy example and QA fixes are not yet published or deployed.

**December 12 deployment:** the hosted website routes to **GKE**, with API, durable
Discussion worker, RAG/Chroma and ERE in cluster. Cloud Run remains the image and
configuration source for GKE releases. Start with the [MS5 engineering record](docs/milestones/ms5/README.md)
and [release automation runbook](infra/runbooks/ms5-release-automation.md). The dated
notes below retain their original deployment and validation scope.

**December 3 integration:** [Main/MS4 synchronization review](docs/milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md)
records the teammate UI/progress updates, reranker automation, retained seven-phase
capabilities and submission packaging. The checked-in cloud RAG configuration uses
**active** reranking; the full local MS4 profile deliberately retains **shadow**.
The December 1 release observations below are historical. This synchronization
uses local tests and CI only; it does not renew hosted acceptance.

**MS4 release, December 1, 2026:** Claim and Discussion now share an evidence-first
workflow: analyze immediately, inspect independent factual checks, optionally
clarify unresolved checks once, then read a concise assessment or the two cases
and arbiter comparison. Range comparisons, source-owned ERE models, guarded
reranking and durable workers are implemented. Reranking stays in **shadow** mode.

This release is merged and deployed at [the hosted app](https://the-antagonist-513806.web.app).
Exact-commit CI and Pulumi deployment checks passed. Real hosted Claim and
Discussion checks completed, including ERE context and generated reports; comment
classification uncertainty and cold-start latency remain documented limitations.

The [release record](docs/milestones/ms4/documents/RELEASE_RECORD.md) separates
local checks, exact-commit CI, deployment and hosted acceptance. See the
[change summary](docs/milestones/ms4/documents/CHANGE_SUMMARY.md),
[application-design deck](docs/milestones/ms4/application-design/README.md) and
[MS4 document index](docs/milestones/ms4/README.md).

<details>
<summary>Earlier implementation and deployment records (dated historical status)</summary>

**December 1 Phase 6 local candidate:** additive on-demand ERE now handles up to
three source-owned predictors after passed factual gates, with validated model
quantities, saved diagnostics and agent/UI context. Legacy results and the approved
evidence-first workflow remain intact. Reranker compatibility is repaired;
measured results support shadow mode, not active promotion. See the
[implementation report](docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md) and
[cloud rollout](infra/runbooks/phase6-model-rollout.md). Not pushed or deployed.

**December 1 selected redesign:** [Option A - Finding first](docs/milestones/ms4/documents/PHASE5_OPTION_A_IMPLEMENTATION.md) is implemented
locally. New Discussion `case-3` and Claim `claim-assessment-2` reports include cited
headlines, with short explanations and expandable evidence. Prompts are
`discussion-cases-10` and `claim-assessment-3`. Older reports remain readable without
regeneration; input, live evidence and optional recovery retain their flow.
The earlier implementation notes below describe their dated versions. Not pushed
or deployed.

**December 1 Phase 5 local implementation:** [Cases, coverage and Claim assessment](docs/milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md)
adds source-specific supporting/opposing cases, computed coverage, an arbiter
comparison and a durable two-sentence Claim assessment. The evidence-first and
optional recovery flow is preserved. Offline suites and bounded real-provider
checks passed after documented fixes; uncertain classification and general semantic
limits remain. Enabled locally for review, default-off for cloud; not pushed or
deployed. Earlier dated status notes below retain their historical scope.

**December 1 local correction:** New Claim submissions use the earlier verification
pipeline immediately, with [optional Single Claim recovery](docs/milestones/ms4/documents/SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md)
after evidence when preparation is enabled. Modern Discussion submits directly, shows evidence/progress,
and offers one optional recovery round before agents. See [implementation and validation](docs/milestones/ms4/documents/PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md).
Awaiting Harel's review; not pushed or deployed. Earlier candidate records below are historical.

**Phase 4 local candidate:** [Shared Discussion preparation and cloud execution definitions](docs/architecture/discussion-preparation-flow.md) are implemented behind default-off flags. Offline validation is complete; real-provider/cloud acceptance is deferred at Harel's request. [Branch publication and local handoff](docs/milestones/ms4/documents/PHASE4_PUBLICATION_HANDOFF.md) records passing CI at `210ff44`; no cloud deployment is implied.

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](docs/milestones/ms4/documents/STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

**November 21 publication QA:** [fresh release checks](docs/milestones/ms4/evidence/main-release-qa-2026-11-21/README.md)
record the current API/frontend/integration tests, data-inventory additions and
remaining cloud access blocker. GitHub publication and cloud deployment are separate.

**November 29 Discussion cloud deployment:** the `dev` API stack runs Discussion with
dispatch and Vertex synthesis enabled, applied through deploy-on-merge (pull request #31).
The [deployment record](docs/milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md)
lists the settings, preview, apply and observed cloud state. Pam decided this; Harel
has not reviewed it, and synthesis is on before the runbook's semantic gate. Hosted
acceptance checks have not run. The cloud statements in the November 21 note below
describe that date.

**November 21 Discussion Live follow-up:** the full bounded local preview runs at
http://127.0.0.1:5175 with the existing UI layout, a real Load example action,
Jev/per-source verification, optional ERE and all three Vertex report roles.
Discussion · Demo remains. The final five real-provider development cases completed
15/15 roles; partial interpretation and documented wording limits remain visible.
See the [current release evidence](docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/README.md),
[workflow](docs/architecture/discussion-verification-flow.md) and
[local runbook](infra/runbooks/discussion.md). The existing shared cloud project is
unchanged: tested artifacts are published, but deployment requires the team's
Pulumi state access and missing IAM/database permissions. Use the
[cloud handoff](infra/runbooks/discussion-cloud-handoff.md). Defaults remain opt-in;
local preview acceptance is not general model-quality or cloud acceptance.

**November 12 documentation reconciliation:** the [November 11 cloud record](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents Firebase Hosting and Google sign-in, API/RAG/ERE Cloud Run services,
Chroma on a VM, a completed ingestion job, a successful Vertex AI ERE
snapshot → select → validate pipeline, and a real FRED-backed API verdict.
Use https://the-antagonist-513806.web.app with an allowlisted Google account.
These are dated deployment observations, not a fresh availability or accuracy
check. **The cloud RAG deployment has MiniLM reranking disabled.** The
[November 12 training record](docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md)
documents six MiniLM reranker training runs on Vertex AI, tracked in W&B; their
weights are not deployed. Held-out ERE forecasting, dashboards/alerts and an
end-to-end cloud ERE request remain unverified or unfinished. See
[Milestone 3 deliverables](#milestone-3-deliverables) for what changed since
Milestone 2 and how to train, deploy, run the pipelines and call the API.

**November 6 ERE integration:** the argument workflow can now attach optional
statistical context after its factual prerequisites pass, with a separate evidence
panel in the UI. The [stage 3 record](docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
describes validation and remaining limits. The initial profile covers explicit
monthly CPI percentage growth → unemployment-rate level. Ordinary year-over-year
inflation is a different metric and remains unsupported by this profile.

This uses the [offline predictor-selection pilot](docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
and [internal frozen-report service](docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md).
Its output is in-sample model-selection context, not a causal finding or a new
factual verdict. Held-out forecasting and uncertainty evaluation remain
unfinished; the later cloud deployment is recorded above.

Martin: start with the [ERE integration review handoff](docs/milestones/ms3/ERE_MARTIN_REVIEW.md)
for the exact changes to your prototype, reproduction commands and questions
awaiting your review.

The [follow-up integration review](docs/milestones/ms3/evidence/argument-integration-review-2026-11-04/README.md) records the documentation, Docker,
regression/live checks and release review requested after the first integration.


</details>

The Antagonist is an AI application built for Harvard AC215 that helps users check
quantitative economic claims against official data. A user submits an argument in
plain language, and Jev extracts its statements and asserted relationships. For each eligible
statement the system retrieves candidate indicators from the Federal Reserve
Economic Data (FRED) catalog, ranks metadata candidates, asks Jev for a
structured interpretation, and applies deterministic
code to verify each eligible claim's calculation.
The interface presents the verdict alongside source observations, calculations and
provenance so users can inspect the evidence behind the result. When the wording
or available evidence is insufficient, the system requests clarification or abstains.

## Table of contents

- [Current capabilities and limits](#current-capabilities-and-limits)
- [Repository structure](#repository-structure)
- [Setup and installation](#setup-and-installation)
- [Testing and evaluation](#testing-and-evaluation)
- [Claim verification walkthrough](#claim-verification-walkthrough)
- [Architecture](#architecture)
- [Models and machine learning](#models-and-machine-learning)
- [Data and model versions](#data-and-model-versions)
- [Milestone 3 deliverables](#milestone-3-deliverables)
- [Milestone 2 deliverables](#milestone-2-deliverables)
- [Milestone 3: plan and remaining work](#milestone-3-plan-and-remaining-work)

**December 1 submission package:** the [presentation and rehearsal guide](docs/milestones/ms4/presentation/README.md) follows the supplied MS3 design. The [current application design](docs/milestones/ms4/application-design/README.md) maps the UI, architecture, data flow, sequence, API and code organization. The [release record](docs/milestones/ms4/documents/RELEASE_RECORD.md) separates deployed checks from outstanding model-quality evaluation.

## Current capabilities and limits

The Single claim flow accepts one person's multi-claim argument. Claims have
independent evidence and results; relationship factual gates and optional ERE
statistical context remain separate. Backend `JEV_API_KEY` is required alongside
`FRED_API_KEY`; the regex grounder has been removed from runtime. See the
[current flow](docs/architecture/argument-verification-flow.md) and
[integration evidence](docs/milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).

The hosted app uses Firebase Google sign-in. Public access admits any verified Google account; the optional API allowlist remains available for restricted deployments. Saved Claim and Discussion sessions remain owner-scoped; this
access gate does not create a social profile or shared workspace. Local Compose and hosted deployment are separate configurations; see
the [auth stack](services/auth/pulumi/README.md) and
[web deployment guide](apps/pulumi/README.md).

The current application checks **one person's argument, with up to six extracted statements**, and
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
| Range comparisons | Highest/lowest checks over every required period in an explicit interval; missing observations block a numerical verdict |

Jev interpretation is followed by typed eligibility checks. Support for an operation does not
mean every wording, measure or combination is supported. Relative dates such as
"last month" use a reference date and time zone so the chosen periods are visible.
The active source-candidate path supports the previous calendar month for explicit
"last month"; other relative phrases may require explicit dates. The
[November 19 integration record](docs/milestones/ms4/evidence/relative-month-integration-2026-11-19/README.md)
documents its local tests and execution evidence; it is not a cloud deployment.

### What you can inspect

The live interface shows the verdict and explanation alongside the selected
series, exact source observations, units, calculation and provenance. You can
open organized evidence details and edit a claim to run a new check. At-a-glance
coverage summarizes completed and unresolved checks. Optional recovery preserves
unchanged receipts. Numerical verification determines factual results; candidate
ranking never supplies a truth probability.
For eligible passed relationships, the **Statistical context** panel can display
a source-owned dynamic regression for up to three predictors, with transformations,
selected lags, model equations, diagnostics, validated long-run estimates and
reproducibility IDs. Legacy frozen and pairwise results remain readable. It also displays explicit unsupported,
unavailable or error states; each claim retains its own factual result.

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
- **Discussion checks up to five contributions.** Paste a complete discussion;
  each source keeps its text, stance, content types, inflammatory label and
  independent evidence. With no supplied title, a generated topic is distinguished
  from participant testimony. Source classification can still be wrong.
- **Cases are evidence-grounded interpretations.** Supporting and opposing
  reports receive verified facts, failed/unresolved checks and eligible ERE
  context. The arbiter compares both without forcing a winner. Opinion and tone
  are separate from stance; an inflammatory comment can still contain a fact.
- **Recovery is optional and bounded.** Evidence remains visible before one
  clarification/recovery round. Unsupported calculations and provider failures
  are distinguished from genuinely missing user context; recovery is not
  guaranteed to resolve an interpretation.
- **Statistical context is not causality.** An eligible passed factual gate may
  attach an in-sample dynamic regression over a longer fitted history. Retained
  predictors, signed model quantities and observed co-movement are not a causal
  conclusion or an independently tested forecast. Missing series data stays
  missing. The frozen CPI → UNRATE profile remains a legacy fallback.
- **History is per browser.** The **History** tab lists the last 10 jobs submitted
  in this browser, with a short text preview kept in `localStorage`. It does not
  sync across devices, and entries disappear when the server's job expires
  (24 hours for a Claim, 7 days for a Discussion by default).
- **Release activation is explicit.** New preparation/report/ERE capabilities
  require matched API, worker and web versions and the configured feature flags.
  See the release record for observed hosted status, rather than treating code
  or a passing fixture as proof of deployment.

For the supported interpretation rules and date handling, see the
[verification flow](docs/architecture/claim-verification-flow.md) and
[time context guide](docs/milestones/ms2/grounding-time-context.md).

## Repository structure

```text
apps/web/           Canonical frontend, demo behavior and browser tests
services/api/       Analysis orchestration, FRED observations and verification
services/rag_api/   Ingestion, cleaning, chunking, Chroma client and reranking
services/ere/       Optional internal frozen ERE report service
services/agents/    Future agent scaffolding; outside the live path
packages/contracts/ Shared Python/JSON/TypeScript request and response definitions
ml/                 Jev prompts/extraction/compiler, period resolution and exporter
configs/            Pinned metadata and reviewed interpretation settings
golden_dataset/    Team-authored claims, regression tests and recorded live results
tests/             Shared backend unit, contract, integration and end-to-end tests
experiments/        Dated investigations and isolated reranker training project
scripts/            Explicit refresh, evaluation and smoke-test commands
infra/              Operations, credentials guidance and recovery runbooks
docs/               Architecture, decisions, research and milestone evidence
artifacts/          Local generated model bundles and outputs; weights are ignored
data/               Local data/workspace directories; not the runtime Chroma volume
compose.yaml        Runtime pipeline and optional test containers
```

Python projects use `pyproject.toml` and `uv.lock`; the frontend uses npm and
`package-lock.json`. Backend tests are centralized; frontend tests stay with the
frontend. See the [test guide](tests/README.md).

The selected reranker's [containerized training project](experiments/harel/semantic-grounding-2026-10/TRAINING.md)
currently lives under `experiments/` with its own locked environment and Dockerfile.
Production code never imports experiments or golden answer specifications.
Exported inference files are restored into `artifacts/` and mounted read-only by RAG.

## Setup and installation

The [hosted app](https://the-antagonist-513806.web.app) uses Firebase Hosting,
Google sign-in and the GKE API. Public sign-in still requires a verified Google
account; public access does not make saved jobs public. See the
[release automation runbook](infra/runbooks/ms5-release-automation.md) for the
current deployment. The [December 1 release record](docs/milestones/ms4/documents/RELEASE_RECORD.md)
preserves the earlier Cloud Run deployment evidence.

**Credential-free start:** install Docker, uv and just, then run `just up` or
`just ms4-up`. Both default to a labelled offline demonstration at
`http://127.0.0.1:5175/app`, with bundled Claim/Discussion examples, cached evidence,
saved reports and automatic smoke checks. No `.env`, FRED/Jev keys, Google
credentials or reranker download is required. Initial image/dependency builds
need network access; with cached images, set `ANTAGONIST_BUILD=false` for a
network-free restart. The API container has no external network route.
See [offline scope and provenance](demo/offline/README.md).

The steps below are for **live-provider mode**: set `ANTAGONIST_MODE=live`
explicitly in `.env` or your shell. They start Claim, pasted Discussion,
both durable workers, recovery, reports, ERE v3 context and shadow reranking.
In live mode, `just up` and direct `docker compose up` remain base-stack diagnostics;
`just ms4-up` enables the full workflow. A failed live request never falls back to fixtures.

The separate [Sites preview](https://evidence-forum-antagonist.harelgabai.chatgpt.site)
uses a temporary connection to Harel's local stack.
Analysis requires his computer, Docker and the connection to remain running.
See the [sharing runbook](infra/runbooks/share-preview.md) for operation and
verified publication details; pushing GitHub main alone does not update Sites.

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
Open `.env` in VS Code and fill both backend credentials. Obtain your Jev key
from your Typesafe account at https://console.typesafe.ai, then set:

```dotenv
FRED_API_KEY=paste_your_fred_key_here
JEV_API_KEY=paste_your_jev_key_here
```

Save the file. Keep your key private and do not commit `.env` to GitHub.
Both keys stay server-side. Jev is required for extraction; disabling it does
not restore the retired regex grounder.

Reports and supported recovery proposals use Vertex AI, separately from the Jev
API. Once per machine, install the Google Cloud CLI and authenticate Application
Default Credentials with an account authorized for your team's Vertex project:

```powershell
gcloud auth application-default login
```

Set these non-browser settings in `.env` (use your own absolute ADC path):

```dotenv
DISCUSSION_VERTEX_PROJECT=your-authorized-project-id
DISCUSSION_VERTEX_LOCATION=global
DISCUSSION_GENERATION_MODEL=gemini-3.8-flash
DISCUSSION_ADC_PATH=C:/Users/your-user/AppData/Roaming/gcloud/application_default_credentials.json
```

The selected model must be available in that project and location. `gcloud auth
login` alone does not create ADC. Only the workers mount the ADC file, read-only;
it is never copied into images or Git. Per-job and daily limits remain enabled
by default. See the [credential runbook](infra/runbooks/credentials.md) and
[Discussion setup](infra/runbooks/discussion.md) for provider permissions.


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
are in the [model setup guide](docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).

### 4. Start the application

Install `just` once if needed: `winget install --id Casey.Just --exact --source winget --scope user`.
Reopen the terminal after installation. With the credentials and model restored,
routine startup is one command:

```powershell
$env:ANTAGONIST_MODE = 'live'
just ms4-up
```

It builds and waits for the healthchecked services, then starts the
Claim polling process. The Claim worker has no heartbeat healthcheck, so a running
process alone is not described as proof of successful analysis. Existing volumes
and jobs are retained. The first start can take several minutes to download
dependencies and build the metadata index.

```powershell
just ms4-status
```

Expect **chroma**, **rag_api**, **api**, **web**, **ere** and **discussion_worker**
to be healthy, **claim_preparation_worker** running, and **ingest** exited with
code 0. At http://127.0.0.1:8001/ready, the reranker should report
`available: true` and `mode: shadow`. Shadow mode runs the weights and records the
proposed ranking while preserving the returned candidate order.

The [startup runbook](infra/runbooks/startup.md) lists the exact Compose overlays,
ports, capabilities and a configuration check that needs no credentials.

### 5. Try your first claim

1. Open **http://127.0.0.1:5175** and choose **Open app**.
2. Choose **Single claim**.
3. Click **Load example**, then **Analyze claim**.
4. Follow live progress on **Claims & evidence**, then inspect **At a glance**
   and **View evidence** for each numerical check.
5. If an interpretation is unresolved, use the optional one-time recovery or
   continue with the available evidence. The short Claim assessment loads below
   the evidence. For Discussion, paste a thread or load its example, then
   inspect **Perspectives** for the arbiter and both cases.

If setup fails, see the [troubleshooting guide](infra/runbooks/troubleshooting.md).

**To stop the full application:**

```powershell
just ms4-down
```

This retains the index, model cache and saved jobs. Do not use `--volumes` when
preserving these records.

### Optional: enable statistical context

The full `just ms4-up` command already enables ERE v3 on the API, workers and
ERE service. It uses fresh FRED histories and the key configured in `.env`.

At **http://127.0.0.1:5175/app**, submit an asserted relationship whose historical
factual checks all pass. Each statement must identify one verified FRED series.
V3 fits up to three distinct premise series jointly against the conclusion’s
series. For example, use the claim that PCE fell by more than 10 percent and
RSAFS fell from March 2020 to April 2020, therefore INDPRO fell over the same
dates. **Statistical context** shows the fitted sample and selection result for
each input. The service uses the common historical window from January 2000
onward and requires complete observations within that window.

The UI shows the sample, transformations, equation and selection outcome. This
is in-sample model context, not causal proof or held-out forecasting performance.

For a scoped legacy/frozen-profile diagnostic, use the separate modes described
in [the ERE service guide](services/ere/README.md). A frozen bundle is not needed
by the full MS4 live-fit profile. An ERE failure never reverses a completed factual
result. Local startup does not deploy or change the hosted application.

### Optional: shorter commands with just

The root [justfile](justfile) provides named shortcuts for the commands above.
It is optional: Docker Compose runs the services, and uv manages Python
dependencies. Install just once on Windows:

```powershell
winget install --id Casey.Just --exact --source winget --scope user
```

Reopen your terminal after installation; restart VS Code if it still cannot find
`just`. From the project folder, run `just` to list the available recipes.

| Command | Action |
|---|---|
| `just ms4-up` | Offline demo; full provider stack with `ANTAGONIST_MODE=live` |
| `just up` | Offline demo; scoped base stack with `ANTAGONIST_MODE=live` |
| `just ms4-status` | Show full application services and the ingestion job |
| `just ms4-logs` | Show full application logs |
| `just test` | Run every offline backend test lane (API, RAG, model export, offline ERE, ERE service and ERE pipeline steps), then the frontend build checks |
| `just lint` | Lint Python with ruff; see [Linting, test lanes and coverage](#linting-test-lanes-and-coverage) |
| `just check-all` | Repeat the offline CI checks locally: lint, lane check, `just test` and the Pulumi tests |
| `just smoke` | Check the running application against real FRED data; requires uv |
| `just ms4-down` | Stop the full application while keeping saved volumes |

To inspect a command without executing it, use `just --dry-run ms4-up`.
The original Docker and uv commands remain available.

<details>
<summary>Optional: run the automated live check</summary>

With the application running and `uv` installed:

```powershell
uv run --project services/api --locked python scripts/smoke_test.py
```

A successful run verifies one-, two- and three-statement submissions through
the live proxy/API, Jev, RAG and FRED.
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
docker compose --profile test run --build --rm ml-ere-tests
docker compose --profile test run --build --rm ere-tests
docker compose --profile test run --build --rm ere-pipeline-tests
docker compose build web
```

`just test` runs all of these.

| Check | What it tests |
|---|---|
| API | Claim interpretation, dates and units, FRED response handling, calculations, evidence guards, contracts, golden regressions and structured request logging |
| RAG | Cleaning, chunking, embedded/HTTP client selection, index reuse/resume, search responses, candidate ordering, fallback and structured logs |
| Model export | Packaging complete model files, validating hashes and refusing incomplete or conflicting exports |
| ML ERE | Offline ERE snapshot integrity and predictor selection |
| ERE service | The frozen ERE report service and its API client |
| ERE pipeline | The Vertex AI pipeline step code in `services/ere/vertexpipeline` |
| Frontend build | Shared-contract consistency, formatting, lint, TypeScript, Node unit/render checks and production compilation |

These backend checks use controlled external responses. Chroma storage tests use
a real temporary database with a fake encoder; they do not download the production
embedding model. No live FRED key is supplied to the test containers, although
Compose still reads the root `.env` for configuration. Image builds may need
internet access. Docker can reuse previously successful build/check layers.
The Compose test services run with `network_mode: none`.

Two real-checkpoint RAG tests are optional and normally skipped unless their
model/evaluation inputs are explicitly supplied. Ordinary RAG test success is not
proof that the selected production weights ran.

#### Linting, test lanes and coverage

- **Lint:** the root [ruff.toml](ruff.toml) sets the Python rules. Only linting is
  enforced; there is no root Python installation and `ruff format` is not run.
  Run `just lint` (or `make lint`), which is `uvx ruff@0.17.6 check .`, the version CI pins.
- **Test lanes:** [scripts/test_lanes.py](scripts/test_lanes.py) decides which test
  files run in which Docker test image. `just test-lanes` fails if a test file belongs
  to no lane or to two. The `lint` CI job runs the same check.
- **Pulumi tests:** each of the ten Pulumi programs has tests that run without cloud
  credentials. `just test-infra` runs them all; CI runs one `infrastructure (<dir>)`
  job per program.
- **Coverage:** the backend floor of 70% gates CI. On pull requests the
  `coverage-report` job also renders backend, frontend and Pulumi coverage, with the
  lowest-covered backend files, into the job summary and a comment on same-repo pull requests.
  It reports; only the backend floor fails a build.

The [test guide](tests/README.md) has the full commands, lane list and coverage details.

### 2. Check the running application

After completing [Setup and installation](#setup-and-installation), run:

```powershell
uv run --project services/api --locked python scripts/smoke_test.py
```

This checks the actual frontend proxy, API, metadata retrieval, reranker-enabled
service and FRED observation path. It checks that returned observations agree
with the calculations and verdicts for one-, two- and three-statement arguments.
It checks statement ownership and keeps relationship assessments unassessed.
This requires the running stack, internet access and server-side Jev/FRED keys.

### 3. Evaluate the golden claims

The golden set contains **174 team-authored claims**. To run just its offline
regression tests, using recorded real observations instead of live FRED requests:

```powershell
uv run --project services/api --locked python -m pytest golden_dataset/test_application.py -q
```

This command runs historical MS2 regressions against `tests/reference/`,
including the 174 claims and additional regression checks. It does not measure
the new Jev extractor. The API test suite above already includes these tests. The unresolved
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

### November 4 pre-MS3 readiness

The [coverage review](docs/engineering/test-coverage-review-2026-11-04.md) records
the current test runs, fixed quantitative-parsing and same-vintage FRED retry bugs,
frontend dependency/image repairs, and remaining live/model/coverage limits.
The CI data-integrity job checks the reviewed `data/manifest.json` inventory;
it does not download private data or rewrite labels. No new full live golden score
is claimed by these fixes.

The [data inventory](docs/data-inventory.md) maps existing datasets and artifacts.
Current index, model and historical FRED candidates passed local DVC recovery;
[Pam's handoff](docs/team/PAM.md#data-versioning-handoff) owns the deliberately
deferred GCS publication and remote restore. The [data guide](data/README.md)
explains the boundaries and local commands.

<a id="latest-command-check-october-20-2026"></a>
### Historical command check: October 20, 2026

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

- **Browser workflows and visuals:** 20 desktop/mobile Chromium checks in the
  [November 12 local CI repair validation](tests/README.md#november-12-ci-repair) cover input,
  review, evidence map, editing, cancellation and demo behavior with controlled API
  responses. Separate checks exercise the real browser, Nginx and analysis API
  with recorded Jev/FRED responses and controlled retrieval. Actual provider
  checks are recorded separately in the [integration evidence](docs/milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).
- **Training environment:** seven offline tests check frozen-data boundaries and
  safe output handling. These do not retrain the production model or measure its quality.
- **Real model parity:** an opt-in CPU test loads the selected weights and checks
  scores/order against recorded predictions. It is a consistency test, not a new accuracy benchmark.
- **CI security checks:** dependency auditing and a scan of the shipped frontend
  image run separately from the four main commands above.

Commands for these checks are in the [test guide](tests/README.md) and
[training guide](experiments/harel/semantic-grounding-2026-10/TRAINING.md).
Fresh human-written evaluation, broader language coverage and a controlled
chunking-quality comparison remain separate from passing the software tests.

## Claim verification walkthrough

With the application running, follow this workflow to check one economic claim
and inspect the evidence behind the result.

### 1. Enter a claim

Open **http://127.0.0.1:5175/app**, choose **Claim**, and paste this into the
argument field, or click
**Load example**:

```text
The U.S. unemployment rate increased from May 2024 to June 2024.
```

Start with one claim with a clear measure and dates; one person's linked argument is also supported.

### 2. Analyze it

Click **Analyze claim**. The backend finds relevant FRED series, interprets the
measure and dates, fetches the required observations, and checks the comparison.
The application opens **Claims & evidence** immediately, shows processing progress
and preserves completed evidence if another check fails.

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
[October 19 recorded response](docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json);
FRED revisions can affect later requests. A different claim may be refuted or
receive an abstention when the interpretation or evidence is insufficient.

### 4. Inspect the evidence

Click **View evidence** on the subclaim to open its details. Review the exact
observation dates, values, units, calculation and source provenance. Expand
**How the claim was interpreted** to check the selected measure, comparison,
reference date and time zone.

Review **At a glance** and the relationship assessment separately from each
factual verdict. A Claim assessment summarizes the available evidence; Discussion
provides an arbiter finding and supporting/opposing cases with expandable sources.

### 5. Change the claim and check again

Click **Edit**, change **increased** to **decreased**, and click **Save claim**.
The application submits the revised wording for a new analysis. With the recorded
values above, the revised claim is **Refuted**. The previous result is replaced
by a fresh analysis; editing hides stale results until it succeeds or the edit is canceled.

For unresolved checks, use the optional recovery action after evidence: provide
the missing measure, date or intended calculation, or continue with available
evidence. Completed unchanged checks are retained. A fresh edit is a new analysis.
Missing observations are not replaced by nearby dates.
For wording such as "last month," use **Reference date for a historical claim**
on the input screen when checking a claim made on an earlier date; otherwise,
relative periods use the submission date and browser time zone.

**Current workflow boundary:** one person’s argument, individual factual checks
and evidence inspection are live. Relationship gates report prerequisite facts;
optional ERE reports add separate statistical context while relationship validity
remains unassessed. Single Claim has a concise, cited assessment. The
**Discussion** tab has its own durable job/report workflow, with supporting and
opposing cases and an arbiter comparison. The input screen no longer offers demo
tabs. A **History** tab reopens recent Claim and Discussion jobs submitted in the
same browser until they expire; it is stored in the browser, not on the server. The [release record](docs/milestones/ms4/documents/RELEASE_RECORD.md) identifies
which source, configuration and hosted checks have actually been deployed.

## Architecture

The frontend sends one person’s argument to the analysis API. Jev extracts
statements and asserted links, then RAG/reranking supplies candidates for each
statement. Jev selections pass through a typed compiler before the API fetches
exact FRED observations and verifies each eligible claim independently. The
response separates those results from factual relationship gates and optional ERE
statistical context. Only passed factual gates with compatible model quantities
reach the private ERE service. It supports source-owned multivariate models and
the legacy frozen profile; causal validity remains unassessed. Discussion applies
the same verification to each source before constructing its cited cases.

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
    User["User enters one person's argument"] --> Frontend["Frontend sends request"]
    Frontend --> API["Analysis API captures reference date and time zone"]
    API --> Extract["Jev extracts statements, context and asserted links"]
    Extract --> RAG["Per statement: metadata search and optional guarded reranking"]
    Chroma[("Chroma database service")] -->|Candidate metadata| RAG
    RAG --> Interpret["Jev source/calculation selections; typed compiler validation"]
    Interpret --> Check{"Can the claim be checked?"}
    Check -->|No| Clarify["Abstain and explain what needs clarification"]
    Check -->|Yes| FRED["Fetch required observations from FRED"]
    FRED --> Verify["Validate evidence and perform the calculation"]
    Verify --> Result["Supported, refuted or evidence-based abstention"]
    Clarify --> Display["Frontend displays the result and available evidence"]
    Result --> Display
    Result --> Gate["Separate relationship factual gates"]
    Gate --> Display
    Gate -->|Passed and eligible| ERE["Optional ERE model or legacy statistical context"]
    ERE --> Context["Separate evidence, provenance and limitations"]
    Context --> Display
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
| ERE service (optional) | Serve hash-verified in-sample predictor-selection context | `services/ere/Dockerfile` | Internal only: `http://ere:8003` |
| Chroma database | Persist metadata chunks and embeddings; serve ingestion and RAG | `chromadb/chroma:1.5.9` image | Internal only: `http://chroma:8000` |
| Ingestion job | Prepare or reuse the persistent search index before RAG starts | Reuses the RAG image | No HTTP port |

The analysis API and RAG emit structured JSON logs with request IDs, timings and
outcomes. The API forwards `X-Request-ID` to RAG so a request can be traced across
services. Normal analysis logs use claim/query hashes rather than raw text, and
HTTP client URL logging is suppressed to protect the FRED key.

MiniLM ranks candidate series; it does not decide whether a claim is true.
Jev supplies the interpretation; typed validation and deterministic calculations
govern the numerical verdict.
Model training runs separately from the application, and normal startup loads
existing weights without retraining.

See the [technical architecture](docs/architecture/current-technical-architecture.md)
for current service boundaries and the [verification flow](docs/architecture/claim-verification-flow.md)
for interpretation and evidence handling. The [documentation index](docs/README.md)
separates maintained guides from dated release evidence and proposed work.
Discussion builds supporting/opposing cases and an arbiter comparison from the
shared evidence record; Claim has its own concise assessment. Both use the same
per-source grounding and deterministic verification boundaries.

## Models and machine learning

The current system combines pretrained and fine-tuned neural models with a
**deterministic verification model**. Each component has a different responsibility:

| Component | What it does | How it is built |
|---|---|---|
| EmbeddingGemma | Converts claims and series descriptions into embeddings so Chroma can retrieve relevant metadata | Pretrained and frozen; not trained by this project |
| MiniLM cross-encoder | Reads a claim together with each candidate description and scores their relevance to improve ordering | Pretrained model fine-tuned by us on economic-series matching pairs |
| Jev 1.14.0 | Extracts statements, context, asserted links and structured per-claim selections | Hosted pretrained model; not trained by this project |
| Typed compiler and deterministic verifier | Validate selected meanings, dates, units and FRED observations, then calculate factual results | Reviewed constraints and exact arithmetic; no learned truth predictor |
| Optional ERE report | Add frozen in-sample predictor-selection context to matching passed factual gates | Offline fitted monthly lagged model; immutable report serving, no request-time training or causal verdict |

### Our trained model: MiniLM

We fine-tuned the cross-encoder using **1,430 training queries**, each paired with
one correct series and four confusing alternatives: **7,150 pairs** in total.
Training ran for three epochs. During live analysis, the saved model runs on CPU
and reranks up to five candidates, while preserving exact-ID and reviewed-alias
priorities. Its relevance score does not determine whether the claim is true.

Ranking evaluation records both improvements and regressions; it is separate
from whole-application verdict accuracy. See the
[training guide](experiments/harel/semantic-grounding-2026-10/TRAINING.md) and
[ranking evaluation](docs/milestones/ms2/reranker-active.md#ranking-recheck).

### Our deterministic model and its MS3 development

Today, Jev interpretation and deterministic numerical checks handle comparisons,
thresholds and supported changes using exact FRED observations. For example,
the engine can compare two unemployment rates and calculate their difference in
percentage points. It abstains when the interpretation or evidence is insufficient.
The numerical verifier is deterministic; it is not a trained time-series predictor.

The [MS3 plan](docs/milestones/ms3/PLAN_ms3_v2.md) extends this foundation with
argument extraction and an **Economic Relationship Engine (ERE)** workflow.
The implemented ERE step attaches a frozen in-sample predictor-selection report
for a narrow monthly CPI-growth/UNRATE profile. Historical subclaims retain their
deterministic checks and verdicts. Held-out forecasting, evaluated uncertainty,
broader statistical coverage and a separate generated explanation remain planned.
The existing report does not establish incremental out-of-sample predictive value
or causation; those claims need their own evaluation and design decisions.

## Data and model versions

| Item | Versioning and storage |
|---|---|
| FRED metadata | Pinned 1,000-series snapshot in `configs/fred_catalog.json` |
| Interpretation rules | Reviewed settings in `configs/catalog.yaml` and `configs/metric_phrases.json` |
| Search index | 1,288 metadata chunks; catalog, chunk and encoder identities select the collection |
| Embedding model | Frozen EmbeddingGemma encoder with a pinned revision; not trained by this project |
| Trained reranker | `cross-encoder-16cd8f0835fdc919`; files validated against a hash manifest |
| Ranking policy | `preserve-rules-dollar-basis-v2`; exact IDs and reviewed rule matches retain priority |
| Analysis contract | `0.10.0`; graph-linked factual results/gates and optional typed ERE envelopes; `verification_check` retains typed calculations |
| ERE service/report | `ere-service-1.0`; profile, method, run/snapshot/report hashes, data vintage and fitted sample accompany the frozen diagnostic |
| Live observations | Required FRED points with acquisition and realtime provenance, not a frozen truth dataset |

Default Compose volumes are `the-antagonist_chroma`, mounted only by the Chroma
server at `/data`, for metadata/documents/embeddings, and
`the-antagonist_hf-cache` for model cache. Observation histories
are not stored in Chroma. Recorded regression observations are separate test
evidence and never an API fallback.

MiniLM performs project-trained neural inference at request time; the optional
ERE service returns an offline fitted model-selection report. `RERANKER_MODE=active` applies
its ordering; `shadow` records a comparison and `off` disables it. Reranking cannot
recover a candidate absent from retrieval. Training and export do not replace the
selected artifact automatically. This describes the local active configuration;
the November 11 cloud deployment uses `off` and has no trained weights in its RAG
image. See [model setup](ml/README.md),
[training](experiments/harel/semantic-grounding-2026-10/TRAINING.md), and
[ranking decisions](docs/decisions/D22-active-reranking-and-model-retirement.md).

Metadata refresh is an explicit development operation, not a startup download:

```powershell
uv run --project services/api --locked --env-file .env python scripts/refresh_fred_catalog.py
uv run --project services/api --locked python scripts/generate_examples.py
docker compose up --build -d
```

A changed metadata fingerprint selects a separate collection; old collections
remain available and partial ingestion resumes. Review model compatibility after
a refresh. Generated examples have grounding labels, not assumed truth labels.

## Milestone 3 deliverables

### Changes since Milestone 2

| Area | Milestone 2 | Added or changed in Milestone 3 |
|---|---|---|
| Input and verification | One claim per request | One person's argument: Jev 1.14.0 extracts statements and asserted links, each eligible subclaim is verified independently, and factual gates are recorded ([argument flow](docs/architecture/argument-verification-flow.md)) |
| Statistical context | None | Optional ERE predictor-selection report after a passed gate, served by [services/ere](services/ere/README.md); contract `0.10.0` |
| Deployment | Local Docker Compose | Google Cloud via Pulumi: API, RAG and ERE on Cloud Run, Chroma on a Compute Engine VM, an ingest Cloud Run job, and the web app on Firebase Hosting |
| Access | Local only | Firebase Google sign-in with an email allowlist, which includes the teaching staff ([auth stack](services/auth/pulumi/README.md)) |
| ML pipelines | Local Docker training and scripts | Vertex AI Pipelines: the ERE bundle pipeline (snapshot → select → validate) and the reranker training pipeline (one-job-at-a-time guard → six runs → compare → MRR@5 gate → publish a release the RAG service can load; the guard, gate and publish steps have not yet run in the cloud) |
| Experiment tracking | None; local training output files | W&B tracking for reranker training on Vertex AI, CPU and NVIDIA T4 ([experiment](experiments/pam/reranker-vertex-ai/README.md)) |
| Monitoring | Local JSON logs | Structured logs in Cloud Logging, with a request ID that links API and RAG entries |
| Tests | Unit, integration and e2e suites | Added API authentication tests, argument and ERE integration tests, and the reranker pipeline's offline tests ([test guide](tests/README.md)) |

### Requirement map

| MS3 requirement | Where it is met | Evidence |
|---|---|---|
| 1. Experiment tracking (W&B) and serverless training on Vertex AI | [experiments/pam/reranker-vertex-ai](experiments/pam/reranker-vertex-ai/README.md) | [Training record with W&B screenshots](docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md) |
| 1. Multi-GPU or distributed training | Not applicable: one T4 trains the ~23M-parameter reranker in about 2 minutes | Same record |
| 2. Serverless deployment | Pulumi stacks under `services/*/pulumi` and `apps/pulumi` | [Cloud deployment record](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) |
| 3. ML workflow on Vertex AI | [ERE pipeline](services/ere/vertexpipeline/README.md), [reranker pipeline](experiments/pam/reranker-vertex-ai/README.md#2-run-the-ml-pipeline) | ERE run `4640159590015565824`; reranker run `3861054446666514432` |
| 4. Production monitoring | Cloud Logging and Cloud Run metrics | [Monitoring and logs](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md#monitoring-and-logs) |
| 5. Working, documented and tested API | [services/api](services/api/README.md), [tests](tests/README.md) | [Deployed `/analyze` response](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/analyze-response.json) |

### How to reproduce training runs

The reranker training runs on Vertex AI as a Kubeflow pipeline deployed with
Pulumi, and every run logs to the W&B project `reranker-vertex-ai`. The W&B API key
is stored as a Pulumi secret and copied to Secret Manager, where the training step
reads it. The experiment guide covers the
[W&B setup](experiments/pam/reranker-vertex-ai/README.md#wb-experiment-tracking),
the [Vertex AI job configuration](experiments/pam/reranker-vertex-ai/README.md#vertex-ai-job-configuration)
and [what pins a run](experiments/pam/reranker-vertex-ai/README.md#what-pins-a-run).

### How to deploy the service

Each component has its own Pulumi stack. Deploy them in this order, running
`npm ci` and `pulumi up` in each folder after setting the configuration its README
lists:

1. [Data: Chroma VM, network and ingest job](services/data/pulumi/README.md)
2. [RAG service](services/rag_api/pulumi/README.md)
3. [ERE service and pipeline](services/ere/pulumi/README.md) (optional)
4. [Firebase sign-in](services/auth/pulumi/README.md)
5. [Analysis API](services/api/pulumi/README.md#deploy)
6. [Web app on Firebase Hosting](apps/pulumi/README.md)

To redeploy after a code or configuration change, run `pulumi up` again in the
affected stack. It rebuilds the image and rolls out a new Cloud Run revision.

### Continuous deployment

GitHub Actions runs the same `pulumi up` on every push to `main`. Each workflow
deploys only when files its stack builds from have changed. Documentation-only
changes (`*.md`) never deploy. Every deployment now waits for the full **Tests**
workflow to pass for its exact current-main SHA, before cloud authentication, and
checks that condition again immediately before Pulumi applies. A scoped PR run,
failed run or stale main commit cannot satisfy that gate. New capability flags
are activated only after compatible service/worker/web revisions are ready.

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

### How to run the ML pipelines

- **ERE bundle pipeline:** [deploy and start a run](services/ere/pulumi/README.md#deploy-and-promote),
  then [inspect it](services/ere/pulumi/README.md#start-and-inspect-pipeline-runs).
  Pipeline code and recompilation are described in [services/ere/vertexpipeline](services/ere/vertexpipeline/README.md).
- **Reranker training pipeline:** [deploy and run](experiments/pam/reranker-vertex-ai/README.md#deploy-and-run).

### How to access the API

The deployed API is https://antagonist-api-dha4u3j3ja-uc.a.run.app, and the web app
is https://the-antagonist-513806.web.app. `GET /api/v1/health` is public. The other
endpoints need a Firebase ID token from an allowlisted Google account, which
`node token-helper.js` in [services/auth/pulumi](services/auth/pulumi/README.md)
provides:

```bash
curl "$API_URL/api/v1/health"
curl -X POST "$API_URL/api/v1/analyze" \
  -H "Authorization: Bearer $API_TOKEN" -H "Content-Type: application/json" \
  -d '{"text": "The U.S. unemployment rate increased from May 2024 to June 2024.", "input_type": "single_claim"}'
```

Endpoints, input and output formats and more examples are in the
[API guide](services/api/README.md). The recorded response is
[analyze-response.json](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/analyze-response.json).

## Milestone 2 deliverables

This is a historical MS2 implementation/evidence index. Capture dates and recorded
limitations belong to those runs; current setup is documented above. Unrecorded
team acceptance or submission cannot be inferred from a later documentation update.

| Deliverable | Files and evidence | Status |
|---|---|---|
| Environment setup | [Environment guide](docs/engineering/environment-setup.md), [setup and installation](#setup-and-installation) | Documented |
| Running local instances | [Screenshot](docs/milestones/ms2/evidence/harel-2026-10-19/running-instances.png), [raw output](docs/milestones/ms2/evidence/harel-2026-10-19/instances.txt), [live readiness screenshot](docs/milestones/ms2/evidence/harel-2026-10-19/rag-readiness.png) | Captured October 19; existing stack |
| Runtime Dockerfiles | [API](services/api/Dockerfile), [RAG and ingestion](services/rag_api/Dockerfile), [frontend](apps/web/Dockerfile) | Implemented |
| Python environments | [API pyproject](services/api/pyproject.toml) / [lock](services/api/uv.lock), [RAG pyproject](services/rag_api/pyproject.toml) / [lock](services/rag_api/uv.lock), [ML pyproject](ml/pyproject.toml) / [lock](ml/uv.lock) | Managed with uv |
| Frontend environment | [package.json](apps/web/package.json), [npm lockfile](apps/web/package-lock.json) | Managed with npm |
| Container orchestration | [compose.yaml](compose.yaml), [setup and installation](#setup-and-installation) | Chroma, RAG, API and frontend, plus the ingestion job |
| Training environment | [Dockerfile](experiments/harel/semantic-grounding-2026-10/Dockerfile), [pyproject](experiments/harel/semantic-grounding-2026-10/pyproject.toml), [uv lock](experiments/harel/semantic-grounding-2026-10/uv.lock), [training instructions](experiments/harel/semantic-grounding-2026-10/TRAINING.md), [exporter Dockerfile](ml/Dockerfile) | Separate reproducible job |
| Credentials | [Key creation steps](infra/runbooks/credentials.md), [.env.example](.env.example) | Runtime injection; no supplied keys |
| Claim, retrieved series and calculation | [Worked example and screenshots](docs/milestones/ms2/evidence/harel-2026-10-19/README.md), [request](docs/milestones/ms2/evidence/harel-2026-10-19/example-request.json), [response](docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json), [logs](docs/milestones/ms2/evidence/harel-2026-10-19/runtime-log-excerpt.txt) | Live capture recorded October 19 |
| Evaluation | [Golden integration report](golden_dataset/integration-report-2026-10-18.md), [test guide](tests/README.md) | Recorded tests and development-set results |
| DVC and Chroma recovery | [Snapshot pointer](data/index-backup.dvc), [recovery guide](infra/runbooks/restore.md), [recorded restore evidence](docs/milestones/ms2/evidence/dvc-restore-2026-10-19.json) | GCS snapshot and isolated restore verified October 19; server-mode recovery instructions updated by PR #4 |
| Chunking comparison | [Existing integration evidence](docs/milestones/ms2/chunked-retrieval-integration.md) | Controlled with/without-chunking experiment pending |
| Presentation | [Editable PowerPoint](docs/milestones/ms2/presentation/antagonist-ms2.pptx), [speaker notes and rehearsal plan](docs/milestones/ms2/presentation/README.md) | Historical assembled material; final rehearsal/submission status is not established by this record |

The instances screenshot renders actual Docker command output for readability;
it is not a Docker Desktop UI capture. The frontend screenshots use the real live
application without mocked responses. This evidence does not establish the final
submitted commit, its startup/reuse checks or Canvas receipt. Keep any verified
submission record separate from current development status.

## Milestone 3: plan and remaining work

The [November 4 MS3 plan draft](docs/milestones/ms3/PLAN_ms3_v2.md), based on
[Harel's completed audit](docs/milestones/ms3/audit/audit-harel.md) as the sole
individual MS3 plan review, maps proposed work to the existing implementation.
It makes argument extraction with Jev or a suitable alternative required,
followed by independent subclaim checks, bounded inference assessment, applicable
ERE evidence and a faithful generated explanation. Predictive information must
not be presented as proof of causation.

ERE research and cloud setup proceed in parallel with the argument workflow.
The draft separates product priorities from tracked training, automated workflows,
serverless inference and monitoring. It defines catalog-wide eligibility with
explicit validated model coverage, concrete files/interfaces, evaluation gates,
owners and a November 4–12 schedule. Debate agents remain optional.

At the November MS3 checkpoint, argument extraction, per-claim verification and factual-gate UI were implemented
with Jev 1.14.0, alongside optional frozen ERE statistical context under contract
0.10.0. Cloud services, Firebase sign-in/Hosting, structured Cloud Logging and the
Vertex ERE bundle pipeline have [recorded execution evidence](docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
MiniLM reranker training on Vertex AI with W&B tracking has a
[recorded run](docs/milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md);
its weights are not deployed. Held-out ERE evaluation, calibrated forecasts, cloud
reranker activation and generated explanation remain unfinished; the deployed
selection diagnostic does not complete MS3.
Harel's audit is finished; further planning does not wait for additional audits.
The [milestone index](docs/milestones/ms3/README.md) preserves the earlier plans
and the unchanged version reviewed by Harel. A discussion record is optional.
