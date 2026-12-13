# Development environment

Use Docker with Linux containers and Compose, uv and just from the repository root. The service-specific lockfiles select dependencies. The frontend uses the checked-in npm lockfile. For a quick demonstration, follow the [offline guide](../../demo/offline/README.md). For live inputs, follow [provider setup](../../infra/runbooks/startup.md).

The [component map](../architecture/README.md) explains how requests move through the services. The [cloud release](../../infra/runbooks/ms5-release-automation.md) is separate from a developer's Compose stack.

## Complete local stack

From the repository root, run `just up` for the credential-free offline application.
It uses bundled receipts, requires no `.env` or model download, and abstains on
inputs outside its recorded examples. First builds need network access for locked
dependencies; cached images can start with `ANTAGONIST_BUILD=false`.

For real provider calls, configure the ignored `.env`, Jev/FRED access, Vertex ADC
and the released reranker as described in the
[startup runbook](../../infra/runbooks/startup.md), then run `just up-live`.

Use `just status`, `just smoke` and `just teardown` for the offline stack. Append `live` to select the live stack. The [justfile](../../justfile) invokes the component tools. Inspect a recipe with `just --dry-run up` before starting it.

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

`just check-all` runs lint, test-lane validation, live Compose configuration checks, the six backend lanes, web checks and the mocked Pulumi suites. See the [test guide](../../tests/README.md) for separate training, browser, integration, data, security and provider checks.

## Python environment boundaries and training

Use `uv sync --project <path> --locked` or `uv run --project <path> --locked ...` with the component's lockfile. The API, ML, ERE service and ERE pipeline use Python 3.13. RAG uses Python 3.14. See [training workspaces](../../experiments/README.md) for the separate frozen recipe and Vertex publication pipeline.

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
