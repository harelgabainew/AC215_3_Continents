# Environment setup

Use Docker Desktop with Linux containers for the complete stack and reproducible
checks. The current images use Python 3.13 for the API/ML, Python 3.14 for RAG, and
Node 22.23.3 for the frontend build. Python dependencies use the committed uv locks;
frontend dependencies use `apps/web/package-lock.json` and `npm ci`. See the
component Dockerfiles for exact pinned image versions/digests.

**Current setup · reconciled December 12, 2026.** Dated host/test
findings below remain historical validation, not tests rerun by this documentation
pass. Jev runs from the API environment. ERE has a locked scientific extra in
`ml`, a lightweight serving project in `services/ere`, and an isolated KFP project
in `services/ere/vertexpipeline`. They are not installed into one shared environment.

The [cloud stack guides](../../infra/README.md#cloud-operations) cover the
implemented Pulumi deployment, Firebase sign-in, private service identity and
Vertex ERE snapshot/select/validate workflow. The
[November 11 evidence](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records cloud execution, not a fresh check: cloud RAG had reranking off, and the
pipeline was in-sample ERE selection, not MiniLM training or held-out forecasting.
That November snapshot does not describe today's deployment. Use the
[current architecture](../architecture/current-technical-architecture.md) and
[release runbook](../../infra/runbooks/ms5-release-automation.md) for current
training, model publication and GKE behavior.

## Complete local stack

From the repository root, run `just up` for the credential-free offline application.
It uses bundled receipts, requires no `.env` or model download, and abstains on
inputs outside its recorded examples. First builds need network access for locked
dependencies; cached images can start with `ANTAGONIST_BUILD=false`.

For real provider calls, configure the ignored `.env`, Jev/FRED access, Vertex ADC
and the released reranker as described in the
[startup runbook](../../infra/runbooks/startup.md), then run `just up-live`.

The optional root [justfile](../../justfile) wraps these commands: `just up`,
`just status`, `just test`, `just smoke`, and `just down`. `just test` runs every
offline backend test lane in Docker (API, RAG, ML, ML ERE, ERE service and ERE
pipeline steps; the Compose test services have no network) and then builds the
frontend. Use `just --dry-run up` to inspect the startup command. Compose remains the runtime, and uv/npm remain the
dependency managers. Installation instructions are in the
[root README](../../README.md#setup-and-installation).

## Frontend development

With the backend running, use Node 22 from `apps/web`:

```powershell
npm ci
npm run dev
```

Open http://127.0.0.1:5176 and choose **Open app** to enter the workspace at
`/app`. Local `/api/v1` requests proxy to
`http://127.0.0.1:8002`; set server-side `API_PROXY_TARGET` if that address differs.
The production Compose frontend is separately available at
http://127.0.0.1:5175. Do not put any provider keys in frontend environment variables.

```powershell
npm run check
npm run audit:check
npx playwright install chromium
npm run test:browser
```

`npm run check` includes contract drift, formatting, lint, types, unit/render
tests and build. Run the pinned Linux browser image for CI screenshot parity;
see the [frontend guide](../../apps/web/README.md#validation).

Node 24.3.0 on the tested Windows host produced a native libuv shutdown assertion
after Vinext export. The earlier Node22 checks passed; a later native Windows integration build also
hit a libuv shutdown assertion after output. The pinned Linux Docker build passed.
Use the recorded command/environment evidence rather than assuming every native
Windows build succeeds. Windows and Linux screenshot
baselines are separate; do not replace one with the other.

For Python changes, use `uv run --project services/api --locked ...` (or the
relevant ML/RAG project) instead of an unrelated global environment. Contract
changes also require [schema and frontend type regeneration](../../packages/contracts/README.md).

Local validation does not replace the planned independent setup rehearsal on
another machine.

## Lint and the full offline check

Python lint uses the root `ruff.toml`, which CI also reads. Only `ruff check` is
enforced; formatting is not. Ruff is not installed into any project environment:
run it through uv with the version CI pins.

```powershell
uvx ruff@0.17.6 check .
```

`just lint` (or `make lint`) runs the same command. `just test-lanes` runs
`scripts/test_lanes.py check`, which fails when a test file belongs to no Docker test
lane or to two. `just test-infra` runs the Pulumi program tests, which need Node and
no cloud credentials. Run them in Linux/WSL for CI parity; the ERE bundle test
creates a symlink, which requires additional privileges on native Windows.
Before opening a pull request, `just check-all` (or
`make check-all`) runs lint, the lane check, `just test` and the Pulumi tests: the
offline checks CI runs, not the browser, integration, security, data-integrity or live checks. The
[test guide](../../tests/README.md) lists each check and its evidence limits.

## Python environment boundaries and training

Use the component projects: `services/api`, `services/rag_api`, `services/ere`,
`services/ere/vertexpipeline`, `ml`, and
`experiments/harel/semantic-grounding-2026-10` for the selected reranker's CPU
training. Each has its own checked-in `uv.lock`; use `uv sync --project <path>
--locked` or `uv run --project <path> --locked ...`. The empty root
`pyproject.toml` placeholder was removed. There is no root installation or
single shared environment: the API/ML/training use Python 3.13, while RAG uses
Python 3.14. ERE serving and pipeline compilation also use Python 3.13.
Contracts are a library locked by consuming projects, not another
runtime service. The frontend uses npm and its own lockfile.

The [training guide](../../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
covers pinned upstream revisions, the CPU container, output mounts, offline
execution, a short real training smoke run and full training. Training stays
outside the default application stack. The dedicated Dockerfile ignore file
allows only its required inputs; the application build still excludes
experiments, credentials, caches and model outputs.

Git attributes preserve frozen training JSONL bytes and explicitly mark PNG
snapshots/WOFF2 fonts as binary. These override the frontend text rule so a new
checkout stays clean without normalizing binary bytes. Asset content is unchanged.

## PowerShell and WSL

Documented Windows commands use PowerShell. Set environment variables with its
syntax there; in Bash/WSL use the equivalent shell syntax rather than pasting
PowerShell assignments. Match the component's supported Python/Node environment.

In Harel's Windows-mounted checkout under `/mnt/c/`, use the configured Windows
`git.exe` from WSL for status, diff, commit and push. During this work it respected
the checkout's line-ending/file-mode configuration and existing authentication;
Linux Git reported misleading whole-tree changes. This is a checkout-specific
note, not a requirement for native Linux clones. Inspect status before normalizing
files or changing Git settings, and preserve committed `.gitattributes` behavior.
