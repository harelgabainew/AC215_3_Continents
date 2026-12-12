# The Antagonist

Evidence-grounded economic claim checking: submit a Claim or a multi-person
Discussion, inspect independently verified facts, and read supporting, opposing
and arbiter reports that cite the available evidence.

**v1.0 consolidation candidate.** This branch organizes the existing application;
it does not introduce a new model, change verdict thresholds or declare a new
published release. The [hosted app](https://the-antagonist-513806.web.app),
[documentation](docs/README.md) and [submission evidence](docs/milestones/ms5/README.md)
are separate from local verification of this candidate.

## Setup and installation

Install Docker with Linux containers and Compose, Python tooling via `uv`, and
`just`. From the repository root:

```powershell
just up
```

Open **http://127.0.0.1:5175/app** and load the Claim or Discussion example.
No `.env`, FRED/Jev key, Google credential or model download is required for this
mode. `just up` explicitly selects offline fixtures even if your environment
selects live providers. First builds need network access for locked dependencies;
cached images can start with `ANTAGONIST_BUILD=false`.

The offline demo runs the actual API, worker, persistence and UI with bundled
receipts. It supports exact example inputs; edited inputs abstain. It performs
no new model inference and does not demonstrate live provider accuracy.
See [offline scope and provenance](demo/offline/README.md).

```powershell
just smoke
just status
just teardown
```

Teardown stops the local stack and retains named volumes and saved analyses.
It does not delete cloud infrastructure.

### Live providers

Follow the [startup runbook](infra/runbooks/startup.md) to configure FRED and Jev
keys, an authorized Vertex project/ADC file and the released reranker.
Then use explicit live commands:

```powershell
just up-live
just status live
just logs live
just teardown live
```

Live mode never silently substitutes offline fixtures after a provider failure.

## Commands

The [justfile](justfile) is the command authority. `Makefile` forwards compatibility
targets to it; historical milestone aliases are hidden from `just --list`.

| Command | Purpose |
| --- | --- |
| `just up` | Credential-free offline application and HTTP/persistence smoke |
| `just up-live` | Complete local provider-backed application |
| `just test` | Six offline backend lanes plus frontend build/quality checks |
| `just test-e2e` | Existing browser/visual suite and isolated browser → API → ERE integration |
| `just check-all` | Lint, lane registration, live Compose configuration, backend/frontend and Pulumi checks |
| `just test-training` / `just test-training-pipeline` | Frozen training and active Vertex publication tests |
| `just coverage` | Backend coverage with the 70% minimum |
| `just deploy` | Dispatch the existing gated GKE release workflow for **remote main** |
| `just teardown [offline\|live]` | Stop the selected local stack while retaining data |

`just deploy` requires authenticated GitHub CLI access. It does not push this
branch or deploy uncommitted files. Normal main merges already trigger the release
workflow. [Release procedures](infra/runbooks/ms5-release-automation.md) describe
the CI gate, image dependencies, Pulumi deployment, smoke checks and rollback.

## Architecture

The [system overview](docs/architecture/system-overview.md) contains the maintained
deployment and request-sequence diagrams. [Technical architecture](docs/architecture/current-technical-architecture.md)
and [verification flow](docs/architecture/argument-verification-flow.md) cover the
implemented boundaries and dated deployment records.

1. Jev extracts source-owned statements and structured interpretations.
2. RAG retrieves and reranks economic indicator metadata.
3. Typed grounding selects an eligible calculation; deterministic code checks
   FRED observations and preserves the calculation receipt.
4. Eligible passed factual gates can attach ERE statistical context.
5. Claim assessment or Discussion agents generate reports from bounded evidence;
   unresolved interpretation and missing evidence remain visible.

Retrieval scores are not truth probabilities. ERE fits are in-sample statistical
context, not causal proof or a replacement factual verdict. Passing software tests
does not establish model accuracy. See [confidence and security safeguards](docs/engineering/ms4-review-safeguards.md).

## Repository structure

| Directory | Responsibility |
| --- | --- |
| `apps/web/` | React frontend, browser tests and Nginx proxy |
| `services/` | API/workers, RAG, ERE, authentication/data infrastructure |
| `ml/`, `configs/` | Shared inference/statistical code and canonical runtime configuration |
| `packages/contracts/` | Shared schemas, examples and generated frontend types |
| `demo/offline/` | Credential-free fixture application |
| `tests/`, `golden_dataset/` | Offline regression, integration and evaluation data |
| `experiments/` | Two actively consumed training workspaces; see their index |
| `infra/`, `.github/workflows/` | Pulumi, GKE, CI/CD and operational runbooks |
| `docs/milestones/` | Submission deliverables, pinned review records and dated evidence |
| `archive/` | Links to preserved research at the pre-cleanup tag |

Component Dockerfiles build different deployable services; Compose overlays select
offline, live, evaluation or scoped development behavior. These are intentional
boundaries. Versioned contracts and ERE readers preserve saved-report compatibility.
They are not discarded as filename duplicates.

## Testing and evaluation

Start with [tests/README.md](tests/README.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
Offline suites use recorded providers; `tests/e2e` provider tests remain opt-in.
`just test-e2e` runs the offline browser suites, not those live-provider tests.
Every PR has an API integration job; main release deployment waits for exact-SHA
CI. Backend coverage is enforced at 70%.

Data/fixture changes must pass `python scripts/check_data_integrity.py`. Refresh
the inventory only after reviewing intentional changes. Index data uses DVC;
raw model weights and credentials belong outside Git and container build contexts.
See [data management](data/README.md) and [model artifacts](artifacts/README.md).

## Submission and history

- [MS5 engineering, evidence and course requirements](docs/milestones/ms5/README.md)
- [MS4 application design and sequence diagram](docs/milestones/ms4/application-design/README.md)
- [MS4 presentation](docs/milestones/ms4/presentation/README.md)
- [All milestone records](docs/milestones/README.md), including the finished MS3 audit
- [Historical research and earlier README](archive/README.md)
- [Team responsibilities](docs/team/README.md)

Old measurements, authorship and failures retain their original context. The
archive tag preserves removed research; this consolidation does not rewrite Git
history or claim new scientific results.
