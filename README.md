# The Antagonist

**Evidence-grounded analysis of quantitative claims in economic discussions.**

Repository name: **`the-antagonist`**. This is the long-lived project repository for **all milestones**, not a disposable MS2 repository. The earlier name “Evidence Forum” describes the project's history; new product-facing material uses **The Antagonist**.

> **Status — October 4, 2026:** documentation and starter-scaffold stage. The supplied starter contains contracts, an API fixture, a new frontend shell, and test scaffolding. Real FRED ingestion, Chroma retrieval, trained-model integration, numerical verification, and containerized end-to-end execution are implementation tasks, not completed capabilities. This documentation package does not create or rename a GitHub repository, modify the supplied starter code, or certify an application deployment.

## What we are building

The Antagonist helps a reader examine the factual claims inside a post or discussion instead of accepting an argument because it agrees with an existing belief. The full product will extract atomic claims, retrieve evidence without taking a side, interpret and check those claims, and organize the results into a shared evidence record. Support and Refute agents will then construct evidence-grounded cases from **the same evidence**, and an Arbiter will synthesize what is established, contradicted, ambiguous, or unresolved.

The goal is better inspection of evidence, not an AI that declares a person, political position, or opinion the winner. Reducing confirmation bias is a research objective; it is not an outcome we have demonstrated.

**The model interprets the claim. The data supplies observations. A deterministic verifier performs supported numerical operations. Agents explain the resulting evidence; they do not manufacture facts or override arithmetic.**

## Current milestone: MS2

Build one small, real, reproducible path:

```text
Text claim
  → candidate FRED metadata retrieved through Chroma
  → Claim Grounding Model / explicitly identified baseline parser
  → exact observations requested from FRED at analysis time (not stored locally)
  → deterministic comparison or justified abstention
  → API response containing evidence and calculation
  → new web interface
```

Only FRED **metadata** is ingested, straight into the Chroma index, which is the only stored data. Observations are fetched from FRED when a claim is analyzed; we keep no local observation store and do not reconstruct point-in-time vintages, because series such as the Chicago Fed NFCI are revised continually (decision [D14](docs/decisions/D14-metadata-only-ingestion.md), team confirmation pending).

For MS2, the minimum integrated input is **one quantitative claim**. A bounded short-discussion mode is a stretch extension after that path works. FRED is the first data source. Other providers, screenshot extraction, advanced graph models, discussion accounts, and the three-agent workflow are deferred—not abandoned.

Our team also plans a small trained grounding baseline and a held-out evaluation set. These are explicit team goals for our hybrid project, distinct from the published LLM-track retrieval deliverables. See the [MS2 implementation plan](docs/PROJECT_GUIDE.md#ms2-plan).

## Team

| Team member | Confirmed primary workstream |
|---|---|
| **Harel** | Repository/GitHub setup; model training, evaluation, and inference adapter; new frontend and UI/UX |
| **Pam** | Virtual environments, dependency reproducibility, Docker, Compose, runtime configuration, and startup documentation |
| **Martin** | FRED metadata acquisition and preprocessing; metadata/chunking; embeddings; RAG and Chroma retrieval; analysis-time FRED observation client |

The detailed plan **proposes Martin** as lead for API orchestration and the deterministic verifier, with Harel reviewing semantics and integration. This makes the “everything else” work explicit, but the team must confirm capacity and ownership before parallel implementation. See decision **D01** in the [tracker](docs/PROJECT_TRACKER.md#decisions). Every component must have a reviewer who can run and explain it.

## Documentation

| File | Purpose |
|---|---|
| [SRS](docs/SRS.md) | Testable requirements, scope boundaries, contracts, safety rules, and acceptance cases |
| [Project guide](docs/PROJECT_GUIDE.md) | Full vision, architecture, repository layout, MS2 work packages, handoffs, schedule, and future expansion |
| [Project tracker](docs/PROJECT_TRACKER.md) | Living task board, decisions, risks, experiments, integration evidence, and milestone checkpoints |

Read the guide first for context, the SRS when implementing, and the tracker when coordinating. The tracker is manual and review-based; it does not monitor GitHub automatically.

## Repository layout

The following is the **target layout**. This package contains only this README and the three documents above. Existing code may be adopted from the supplied starter; future directories are created when there is actual work to put in them.

```text
the-antagonist/
├── README.md
├── CONTRIBUTING.md                 # Collaboration rules; adopt/update from starter
├── apps/web/                       # New frontend; Harel
├── services/api/                   # HTTP API, orchestration, verifier
├── services/rag_api/               # RAG API: FRED metadata → Chroma, POST /search; Martin
├── ml/                             # Generation, training, evaluation, inference; Harel
├── packages/contracts/             # Shared types, schemas, interfaces, examples
├── configs/                        # Reviewed catalog and non-secret configuration
├── data/                           # FRED metadata ingestion code; Chroma index (ignored)
├── artifacts/                      # Local/generated models and reports; ignored by default
├── infra/                          # Pam's deployment material and runbooks
├── experiments/{harel,pam,martin}/  # Personal investigations; never runtime dependencies
├── docs/
│   ├── SRS.md
│   ├── PROJECT_GUIDE.md
│   ├── PROJECT_TRACKER.md
│   ├── product/                    # Approved specifications and UI decisions
│   ├── architecture/              # Contracts and component details
│   ├── research/                  # Data/model cards and experiment reports
│   ├── decisions/                 # Approved architecture decisions
│   ├── meetings/                  # Notes and action items
│   └── milestones/{ms1,ms2,ms3,ms4,ms5}/
├── tests/                          # Unit, contract, integration, end-to-end tests
├── scripts/                        # Repeatable developer and evidence-export commands
├── .github/                        # CI, review ownership, issue/PR templates
├── pyproject.toml                  # Integration/development environment
├── Makefile                        # Documented shortcuts
└── compose.yaml                    # Planned; Pam implements and validates
```

## Getting started

### 1. Adopt the documents and starter deliberately

Create the GitHub repository as `the-antagonist`, add the team, and place these documents at the paths above. The earlier hosted demonstration stays unchanged. Rebuild the frontend in this repository; use the old interface as a visual/interaction reference, not as evidence that the new pipeline works.

If adopting the supplied starter, complete **MS2-001** in the tracker: update product branding, rename the personal experiment directory to `experiments/pam/`, and update ownership documents and templates. Existing `ef_*` Python imports and `EF_*` environment variables are legacy internal identifiers. Keep them working until a dedicated, tested rename changes all consumers together. This README does not pretend that rename already happened.

### 2. Bootstrap the adopted starter locally

These commands describe the **existing starter**, not a standalone runnable application bundled with these four Markdown files. First adopt the starter files. Pam must validate a Python runtime compatible with its declared `>=3.12,<3.14` range and the chosen ML dependencies; Harel and Pam must pin a compatible frontend runtime.

```bash
# From the adopted code repository; network access is needed for first installation.
uv sync
uv run python scripts/check_scaffold.py
uv run pytest
```

For an explicitly synthetic API/UI contract demonstration, use two terminals:

```bash
# Terminal 1, repository root
uv run python scripts/run_fixture_api.py
```

```bash
# Terminal 2, repository root
cd apps/web
npm install
npm run dev
```

The existing fixture accepts only its exact bundled synthetic sample. It is not live FRED evidence and is not a trained-model result. The starter's readiness endpoint intentionally reports that real analysis is unavailable.

Generate and commit **real** lockfiles during environment setup. After lockfiles are reviewed, use `uv sync --locked`, `uv run --locked …`, and `npm ci` in repeatable installation/test paths. Do not invent lockfiles or silently regenerate them during a submission demonstration. [uv reference](https://docs.astral.sh/uv/concepts/projects/sync/)

### 3. Implement the one-command MS2 target

The proposed root command is:

```bash
make run
```

**Not yet implemented for real analysis.** Pam will wire it to build/start the services and prepare or restore the explicitly selected data/index artifacts. Prerequisites, secrets, model artifact location, and network access must be documented. Real analysis needs `FRED_API_KEY` and network access at runtime because observations are fetched from FRED per claim (D14). A saved real run may be shown as a demo backup only when labeled as recorded; fabricated fixture output must never substitute for it.

Do not expose the unauthenticated starter publicly. Keep FRED keys server-side and out of commits, logs, images, and frontend variables. See the guide for the provider-terms review and deployment gate.

## Branches and collaboration

Use short-lived task branches and reviewed pull requests into `main`. Integrate throughout the milestone rather than joining three isolated implementations at the end. Preserve each submitted version on the required milestone branch and record its commit plus data/index/model versions. Continue later work in the **same repository**.

Personal experiments must record a question, inputs, command, results, and next action. Promote reusable code into `ml/` or a service; do not import production code from `experiments/`.

## What “done” means

A component is done when it has a working implementation, documented inputs/outputs, versioned dependencies/artifacts, relevant tests, a successful consumer handoff, and a teammate review. A filename, a UI placeholder, or a synthetic example is not proof of a working data pipeline.

The [tracker](docs/PROJECT_TRACKER.md) records the evidence. No live implementation task is marked done simply because these documents now exist.

## Submission and source notes

The supplied MS2 screenshots and the official page specify the `milestone2` branch, full commit hash on Canvas, and a 15-minute team presentation with shared accountability. The published deadline checked October 4, 2026 is **October 20, 2026, 10:00 PM Eastern Time**. Check Canvas/Ed for later instructions. [Official MS2](https://harvard-iacs.github.io/2026-AC215/milestone2/)

Course requirements, project decisions, and proposed implementation details are separated in the guide. No performance scores or completion claims in this documentation are experimental results. Code licensing, source permissions, and public deployment review remain explicit setup decisions—not assumed permissions.
