# V1 consolidation: cleanup and verification

**Local candidate, December 12, 2026.** Work is on `chore/v1-consolidation`, based
on `0dc571633e6d042c8a032e385db939a6a3936d94`. No commit, branch push, merge,
cloud deployment or infrastructure deletion was performed in this phase.
The remote rollback tag remains `archive/pre-v1-cleanup`.

The subsequent [full QA pass](v1-full-qa-2026-12-12.md) adds measured coverage,
security scans, fresh-checkout reproduction and bounded live-provider checks,
and records the browser scheduling and documentation fixes found afterward.

## What changed

| Area | Change and effect |
| --- | --- |
| Historical research | Removed 6,036 inactive experiment/retired-script files from the working tree. Original notebooks, prompt iterations, multiple copied source versions and provider dumps remain at the archive tag, linked from the single [archive index](../../archive/README.md). |
| Empty scaffolds | Removed 18 comment-only API/agent modules and three comment-only configuration files after finding no code consumers. The API suite checks the surviving application. |
| Required evaluation input | Copied the browser evaluator's development cases to `tests/fixtures/discussion-evaluation/cases.json`; SHA-256 `8180e5f245011e23093f6fd47fd08a1c44b2c99d3b5cbbb1fab92f5c18584933` matches the original bytes. Updated the evaluator default and recorded provenance. |
| Canonical local profile | Renamed `compose.ms4.yaml` to `compose.live.yaml` and `check_ms4_compose.py` to `check_live_compose.py`; updated executable callers and CI. The overlay's environment values and services are unchanged. |
| Commands | Product commands live in `justfile`; `Makefile` delegates. Historical milestone aliases remain hidden for compatibility. `just up` explicitly selects fixtures; `just up-live` explicitly selects the full provider stack. |
| Offline tests/builds | Added a small Compose wrapper that uses `.env.example` and inert FRED/Jev interpolation values. Offline tests and image builds now work without real credentials; the earlier recipes failed before starting tests when those variables were missing. |
| Browser command | `just test-e2e` runs the existing browser suite plus the isolated API/ERE integration stack and cleans up only its own temporary Compose project, including on failure. |
| Deployment command | `just deploy` dispatches the existing gated GKE workflow for remote `main`. It does not publish local files. This command was dry-run inspected, not executed. |
| Hygiene | Expanded Git/root Docker exclusions for credentials, local Chroma/SQLite stores and raw model weights. Applied corresponding exclusions to both training Dockerfile-specific contexts, which override the root rules. Templates and DVC pointers remain included. |
| Documentation | Replaced the long milestone announcement stream in root/docs READMEs with current entry points; retained historical versions in Git. Added deployment and request-sequence diagrams. Historical research links now point to immutable archive sources. |
| Data inventory | Intentionally refreshed `data/manifest.json`: 6,735 entries before, 1,261 after. The reduced inventory retains active inputs, fixtures, submission evidence and external pointers. |

The candidate tree contains about 3,000 files instead of 9,055, and is roughly
100 MiB smaller. These are working-tree reductions; existing Git history and the
archive tag still retain the old blobs. No history rewriting was performed.

## What remains intentionally separate

- Both active training workspaces, their locks, tests and provenance remain at
  their established paths. Docker, CI and Vertex/Pulumi consume them.
- Different service Dockerfiles and Compose overlays implement different services
  or execution modes. They are not interchangeable duplicate versions.
- Versioned shared contracts, ERE readers and saved-report compatibility remain.
  No verdict threshold, scientific model, report schema or serving algorithm was
  retuned by this cleanup.
- Milestone deliverables and submitted evidence remain in the branch. The finished
  MS3 audit and its pinned review target were not reopened or edited. Some other
  historical documents received link-only repairs to preserved source files.
- The RAG metadata walkthrough notebook remains as a documented development
  example; it is excluded from runtime images. Inactive prototype notebooks were
  archived.
- The separate OneDrive checkout and its uncommitted work remain untouched.

## Command behavior

| Command | Scope |
| --- | --- |
| `just up` | Offline fixture API/UI, regardless of a live mode in the environment |
| `just up-live` | Full local live-provider profile; credentials and model files required |
| `just test` | Six offline backend lanes and frontend build/quality checks |
| `just test-e2e` | Offline browser/visual and browser-to-API integration suites |
| `just deploy` | GitHub workflow dispatch against remote `main`; requires GitHub authentication |
| `just teardown` / `just teardown live` | Stop the chosen local stack, retaining named volumes and saved analyses |

Direct `start_app.py` invocation still supports `ANTAGONIST_MODE` for existing
automation. New `--mode` arguments take precedence. Historical `ms4-up` now
aliases the offline product entry point; use `up-live` for providers.

First builds still download pinned dependencies/base images. Cached images can
start without downloads. Offline fixtures demonstrate the real application flow,
not live extraction accuracy or arbitrary-input provider behavior.

## Verification

Validation receipts are local under
`artifacts/v1-consolidation-phase2-20261212/`; they are ignored and not deployed.

| Check | Result |
| --- | --- |
| Full API lane through the corrected command surface | 5,743 passed |
| RAG | 178 passed, two expected live skips |
| ML export / offline ERE / ERE service / ERE pipeline | 7 / 57 / 121 / 248 passed |
| Original frozen training tests | 7 passed |
| Vertex training/publication tests | 72 passed |
| Frontend quality gate | Contract generation check, format, lint, types, 233 unit tests and production build passed |
| Browser workflows / visual regression | 158 passed, six opt-in/mode-specific skips |
| Browser → API → ERE integration | 11 passed |
| Explicit offline startup despite `ANTAGONIST_MODE=live` | HTTP/worker smoke passed; unknown input abstained; saved reports available |
| Offline browser examples/history | Desktop and mobile both passed |
| Local teardown | Test stack stopped; its named data volume still exists |
| Infrastructure programs | All ten programs passed; ERE ran in Linux because of the native Windows symlink restriction described below |
| Live Compose configuration | Eight services, matching flags, worker-only read-only ADC, shadow reranker and loopback ports passed; no live calls |
| Hygiene | 13 dummy sensitive/model paths excluded by Git and each of three actual Docker contexts; public control file retained; probes removed |
| Data integrity and test registration | 1,261 registered files passed; every Python test assigned to a lane |
| Lint and focused command/CI tests | Passed |
| Diagram rendering | All 33 Mermaid blocks rendered with Mermaid 12.4.1 in isolated Chromium; new diagrams visually inspected |
| Embedded images | All 20 local image links resolve |

The existing MS4 runtime sequence failed Mermaid parsing because semicolons were
interpreted as statement separators. Four labels now use conjunctions instead;
the historical sequence and meaning are unchanged.

The native Windows infrastructure run passed four programs, then hit `EPERM`
while creating an ERE test symlink. The same current ERE JavaScript/tests passed
all 27 checks in the cached Linux test environment with current files mounted
read-only. This is an OS permission limitation, not a disabled assertion or a
change to deployment code. CI runs these checks on Linux; local full
infrastructure testing on Windows needs symlink privileges or a Linux environment.

A wider link inventory also found 55 historical links whose targets were already
absent at the archived commit, mostly old local-only evidence and retired code.
None was introduced by this cleanup; current entry-point links and embedded image
links resolve. The missing historical artifacts were not fabricated or silently
copied from private local output. See `documentation-audit.json` in local receipts.

No fresh provider/model accuracy measurement, live cloud check or GitHub CI run is
claimed for this unpushed candidate. Local checks are not a publication receipt.

## Review and eventual publication

Review the reduced tree, command changes and archive links on this branch. Any
future push should run GitHub CI on that exact candidate before merging. Keep the
archive tag and milestone evidence available to graders. No release/version tag
or application package version was changed during this organizational pass.
