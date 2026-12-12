# V1 consolidation: Phase 1 safety and dependency audit

**Status: completed read-only audit, December 12, 2026.** No application,
infrastructure, workflow, dependency or dataset changes; no deletions or moves.
This report is a local, uncommitted addition on `chore/v1-consolidation`.
Only the archive tag was pushed. No branch or `main` changes were pushed, and
no deployment was requested or performed in this phase.

## Snapshot and checkout

| Item | Verified result |
| --- | --- |
| Audited working commit | `0dc571633e6d042c8a032e385db939a6a3936d94` |
| Remote `main` at snapshot | Same commit |
| Lightweight tag | [`archive/pre-v1-cleanup`](https://github.com/harelgabainew/AC215_3_Continents/tree/archive/pre-v1-cleanup) |
| Remote tag | Pushed successfully; `git ls-remote` returned the same commit |
| Tag type | `git cat-file -t archive/pre-v1-cleanup` returned `commit`, confirming a lightweight tag |
| Working branch | `chore/v1-consolidation`, created from that commit |
| Working directory | `C:/Users/gabai/Documents/Codex/antagonist-ui-review-20261212` |
| Initial working-tree status | Clean |

The original OneDrive checkout remains on `surgical-reliability-2026-12-12` at
`0d33829cafc38d6cddf40f4a9e87e5f8714a8f1f`, with pre-existing modified and
untracked work. It was not switched, reset, stashed or cleaned. The archive tag
protects the committed release; it does **not** capture that separate uncommitted
work or ignored local artifacts.

For a separate recovery checkout, without overwriting existing work:

```powershell
git worktree add --detach ../antagonist-pre-v1-restore archive/pre-v1-cleanup
```

This recovery command is documented, not executed.

## Decision: blanket folder deletion is unsafe

Static inspection found no imports of `experiments`, `tests` or `golden_dataset`
in the checked serving/ML/contract packages. However, **builds, CI, training,
evaluation tools and submission documentation depend on the proposed legacy
paths**. An absence of runtime imports is not permission to remove the folders.

| Path or candidate | Actual dependency and effect of deletion | Disposition for a later phase |
| --- | --- | --- |
| `experiments/pam/reranker-vertex-ai/` | Active Vertex training/publication code, Docker targets and Pulumi program. [Deployment workflow](../../.github/workflows/deploy-reranker.yml#L39), [CI training job](../../.github/workflows/test.yml#L504), infrastructure matrix, `justfile` and `Makefile` use it. Its [Pulumi pipeline](../../experiments/pam/reranker-vertex-ai/pulumi/pipeline.js#L65) constructs Docker/template paths from separate path components. | Keep. A future relocation must update all consumers, locks, relative paths, Docker ignore exceptions and workflow triggers together. |
| `experiments/harel/semantic-grounding-2026-10/` | Shared retrieval implementation and frozen training data. [Pam's trainer](../../experiments/pam/reranker-vertex-ai/train_reranker.py#L21) adds this directory to `sys.path` and imports `retrieval`; its Dockerfile copies the code and data. [Training CI](../../.github/workflows/reranker-training.yml#L43), `Makefile` and release-trigger tests also depend on it. | Keep the required code/data and provenance. The directory is not purely abandoned research. |
| `docs/milestones/ms3/evidence/ere-stage1-2026-11-06/` | [ML Dockerfile](../../ml/Dockerfile#L49) copies it into the ERE pipeline test image. [Pipeline tests](../../services/ere/vertexpipeline/tests/test_steps.py#L274) read `selection-report.json` and `run-manifest.json`; another test module does the same. `.gitattributes` preserves exact report bytes. | Keep until test fixtures, Docker COPY paths and byte-preservation rules are deliberately migrated. Serving image stages do not use this test-only COPY. |
| `experiments/harel/ms4-discussion-synthesis-2026-11-19/inputs-v2/cases.json` | Default input for the [browser discussion evaluator](../../apps/web/scripts/evaluate-discussion-live.mjs#L117). | Keep or explicitly migrate the evaluator input before archiving the experiment. |
| MS4 discussion/Phase 3/Phase 5/Phase 6 evidence | [Evaluation Compose](../../compose.discussion-evaluation.yaml#L49) mounts discussion evidence. `freeze_preparation_evaluation.py`, `review_phase5_offline.py` and `benchmark_phase7_workers.py` read dated evidence. | Retain selected inputs, or archive the dependent developer tools with a clear historical reproduction path. These are not production serving imports. |
| `experiments/` and `docs/milestones/` data broadly | [Data integrity checker](../../scripts/check_data_integrity.py#L37) inventories these trees. The current manifest registers **5,499 experiment files and 1,182 milestone files**. Deleting a registered file without reconciling the manifest fails CI. | Review a precise allowlist, preserve evidence provenance, then refresh the inventory intentionally and rerun its check. Never refresh merely to conceal an accidental deletion. |
| `docs/milestones/` documentation | Root/docs READMEs, architecture guides, runbooks, project tracker and AGENTS instructions link to milestone evidence and deliverables. The finished MS3 audit and its review target must remain discoverable. | Keep the submission evidence and pinned audit. Any later historical consolidation needs explicit tag links and repaired current links. |
| `scripts/archive/ms2/`, `scripts/export_ms2_evidence.py` | Archived parser scripts are described as historical; the exporter is a comment-only scaffold. No current CI or serving-code caller was found for these exact archived paths/exporter. Documentation still references them. | Candidates for a later, explicit archival pass with documentation repair. They were not deleted. |
| `scripts/smoke_calculations.py` | Retired wrapper deliberately exits with migration guidance, but [Makefile line 46](../../Makefile#L46) still invokes it from `make smoke`. | Existing stale command identified. Fix the Makefile target before considering removal; not changed during this audit. |
| Other `smoke_*` scripts | `smoke_test.py` is used by startup, live tests and other scripts. Reranker smoke helpers have current imports and unit tests. | Keep. An old-looking filename does not establish that a script is unused. |

No direct legacy-directory dependency was found in the inspected executable
files under `infra/`; the training Pulumi program lives under `experiments/`
instead. Root Compose variants, Dockerfiles and the workflow matrix were checked
separately. Literal searches were supplemented by inspection of relative-path
construction and `sys.path` manipulation in the training code.

## Tracked artifacts

Sizes below are the sum of committed blob sizes in the current tree, not Git
packfile size, download size, disk allocation or unique content after deduplication.

| Scope | Files | Bytes / MiB |
| --- | ---: | ---: |
| Entire tracked tree | 9,055 | 235,417,483 / 224.51 MiB |
| `experiments/` | 6,115 | 111,933,702 / 106.75 MiB |
| `docs/milestones/` | 1,951 | 105,951,156 / 101.04 MiB |
| Four largest historical evidence ZIPs | 4 | 64,790,633 / 61.79 MiB |

The four largest ZIPs are `results/evidence.zip` in these experiment directories:

- `experiments/harel/jev-grounding-v4-2026-11-04/` — 18,654,942 bytes.
- `experiments/harel/jev-grounding-v2-2026-11-04/` — 17,108,044 bytes.
- `experiments/harel/argument-decomposition-v2-2026-11-04/` — 15,477,713 bytes.
- `experiments/harel/jev-grounding-v3-2026-11-04/` — 13,549,934 bytes.

These are registered scientific evidence, not oversized model weights. They are
possible bulk-archive candidates after deciding which submission evidence to
retain and providing immutable retrieval links/checksums. Removing them from a
future tree would not remove their existing Git history or guarantee a smaller
full-history clone. No history rewriting is proposed in this phase.

Artifact checks found:

- The only tracked `.env`-named file is `.env.example`. Its `FRED_API_KEY`,
  `JEV_API_KEY` and `DISCUSSION_GENERATION_API_KEY` values are empty. Token-count
  settings are numeric limits, not authentication tokens.
- No tracked Chroma store, SQLite database/header, `.venv`, `node_modules` or
  Python bytecode-cache tree was found in the inspected tree.
- No tracked `.pt`, `.pth`, `.bin`, `.safetensors`, `.onnx`, `.pkl`, `.pickle`,
  `.joblib`, `.h5` or `.ckpt` model file was found. No Git LFS pointer was found.
- `data/index-backup.dvc` is a small tracked pointer, not a committed index store.
  It describes seven external files totaling 12,296,953 bytes. Remote availability
  was not checked; the pointer belongs in Git.
- There are 6,766 tracked `.json`/`.jsonl` files. Many are deliberate receipts,
  fixtures and historical results. No JSON file in a conventional `tmp`, `temp`,
  `dump`, `dumps`, `debug` or `scratch` path was found by the filename heuristic.
  This is not a claim that every recorded output needs to remain in the v1 tree.
- Eleven tracked ZIPs were inspected by member name: no member name indicated an
  `.env`, key, database or common model-weight file. Compressed contents were not
  subjected to the credential-pattern scan.
- A redacted scan of tracked UTF-8 text found no matches for the inspected private
  key material, GitHub token, Google OAuth/API-key, AWS access-key, OpenAI-style
  secret or JWT patterns. This bounded scan does not certify all formats, archive
  contents, Git history or ignored/untracked files as secret-free. No credential
  values were printed in the audit inventory.

The existing ignore rules exclude local `.env` files, the configured Chroma
directory and `artifacts/` outputs. They do not replace the tracked-file audit.

## Fresh verification and scope

| Check executed in this phase | Result |
| --- | --- |
| Local/remote tag SHA and lightweight type | Passed |
| Current working branch and initial clean status | Verified |
| `python scripts/check_data_integrity.py` | Passed: 6,735 versioned files |
| `python scripts/test_lanes.py check` | Passed, exit 0 |
| Existing `test_runtime_import_boundary()` invoked directly through `runpy` | Passed; this is one static check, not a full pytest suite |
| Extended AST scan of ML, API, RAG, ERE and contract Python sources | 140 files; no static imports of `experiments`, `tests` or `golden_dataset` |
| `rg` / `git grep` and tracked-file inventory | Completed for build, Compose, just/Make, CI, infrastructure, source/test imports and script references |

The standard-library audit and checks used the installed Python interpreter;
no root project environment or dependency installation was created. Static
inspection does not prove arbitrary dynamic import behavior. No full application
tests, live-provider checks, cloud checks, CI run or deployment were initiated for
this documentation-only phase.

Detailed redacted metadata is local and ignored at
`artifacts/v1-consolidation-phase1-20261212/audit-inventory.json`.
The report above contains the findings needed for review without that local file.

## Proposed next phase, not executed

1. Define a file-level keep/archive list. Keep the two active training directories,
   current fixtures, MS5 submission evidence and the finished MS3 audit.
2. Address the stale `make smoke` reference and any selected developer-tool inputs
   before removing their targets. Relocating active training is a separate change,
   not a prerequisite for a conservative cleanup.
3. Archive only reviewed historical bulk; preserve dates, authorship, hashes and
   accessible tag links. Refresh the data manifest, path filters, byte-preservation
   rules and current documentation only for the approved moves/deletions.
4. Run the relevant data, training, ERE, infrastructure and offline-start checks
   for actual changes, then full CI before any eventual merge to `main`.

No file or directory has been approved for deletion by this audit alone.
