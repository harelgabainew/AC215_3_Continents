# Repository tools

Use the [justfile](../justfile) for ordinary tasks. Run scripts from the repository root under their component's locked environment. Provider-backed tools can incur usage. Check their documented inputs and outputs before running them.

## Setup and release tools

| Entry point | Responsibility |
| --- | --- |
| `start_app.py` and `offline_compose.py` | Select the offline demo or the explicitly requested local provider profile |
| `check_live_compose.py` | Render the full provider profile with placeholders and validate its configuration |
| `test_lanes.py` and `test_e2e.py` | Check test registration and run the browser/integration stacks |
| `run_backend_coverage.py` and `combine_backend_coverage.py` | Collect compatible reports and enforce the backend floor |
| `check_data_integrity.py` | Check registered inputs and detect extra, missing or changed data |
| `require_release_ci.py` and `wait_release_deployments.py` | Gate deployments on current main, CI and required upstream releases |
| `run_reranker_pipeline.py` and `sync_gke_reranker.py` | Launch training and reconcile a confirmed model publication |
| `post_deploy_smoke.py` | Run configured service probes after deployment |

## Evaluation and reproducibility

Run commands from the repository root. Python commands that import project
packages use `uv run --project services/api --locked python scripts/<name>.py`,
unless a module invocation is specified below. The [justfile](../justfile)
provides shortcuts for common local runtime and validation commands.

| Script | Purpose | External access |
|---|---|---|
| `discussion_acceptance.py` | Frozen 40-case candidate integrity, declared-corpus lexical overlap, label-free export and provisional selected-field scoring; [protocol and commands](../golden_dataset/discussions/acceptance-v1/README.md) | None; human review, factual oracles and model acceptance remain separate |
| `evaluate_discussion_live.py` | Explicit development case lane or instrumented local worker, immutable inputs, all-attempt evidence and shared Vertex budget ledger; use `--allow-live` only with configured local identity and provider | Real Jev/RAG/FRED/optional ERE and Vertex; [protocol](../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/EVALUATION_PROTOCOL.md) |
| `replay_discussion_generation.py` | One explicit role call against a saved evidence record, no job mutation or re-verification; reuse original budget ledger | Vertex only; component replay, not end-to-end acceptance |
| `discussion_validation_budget.py` | Transactional US$5 evaluation reservation ledger; uncertain calls retain reserves, includes reasoning tokens | No calls itself; imported by evaluation tooling only |
| `export_discussion_trace.py` | Convert an owner-exported public DiscussionJob JSON to allowlisted metadata with aliased source IDs; excludes text, authors, narratives, quotes and URLs | None; uses the locked contracts environment and local catalog |
| `audit_runtime_artifacts.py` | Inspect first-party files inside built runtime images for test/evaluation/golden/experiment data and credentials | None; mount read-only and run with Docker `--network none`; third-party dependencies are outside its scope |
| `evaluate_arguments.py` | MS4 graph-aware 12-case development regression: extraction, annotated interpretation, independent compare/value/cross/change arithmetic, explicit coverage gaps and gate/result-reference checks; run as `python -m scripts.evaluate_arguments --output artifacts/NEW-RUN` | Running local proxy/API/RAG/ERE, active reranker and backend Jev/FRED credentials; [protocol](../docs/milestones/ms4/evidence/jev-baseline-2026-11-19/README.md), [evaluator integration](../docs/milestones/ms4/evidence/evaluation-integration-2026-11-19/README.md) |
| `check_data_integrity.py` | Check Git-versioned data/evidence and DVC pointer bytes against the reviewed registry; `--refresh` explicitly records intentional changes | None; Python standard library and Git. Does not verify cloud objects. See [data versioning](../data/README.md). |
| `smoke_test.py` | Live one/two/three-claim arguments through the web proxy | Running API/RAG, Jev and FRED |
| `smoke_ere.py` | Real HTTP readiness/capabilities, matching diagnostic and YoY refusal against the standalone frozen-report service | Reachable ERE service only; no FRED or Jev calls |
| `smoke_argument_ere.py` | Live two-claim argument through Jev, RAG, FRED, factual gates and the HTTP ERE service; asserts exact metrics and preserved limits | Running web/API/RAG and enabled ERE; backend Jev/FRED credentials |
| `share_preview_gateway.py` | Authenticated, bounded temporary bridge from Sites to the local stack; see [sharing runbook](../infra/runbooks/share-preview.md) | Local stack and separately configured tunnel; token supplied at a hidden prompt |
| `smoke_arguments.py` | Live production pipeline, including amount, annual-mean and cross-series checks | Jev/FRED credentials and running RAG |
| `smoke_reranker_active.py` | Verify active HTTP retrieval ordering, candidate preservation and concurrency against saved checkpoint predictions | Running RAG and local evaluation output |
| `smoke_reranker.py` | Capture shadow-off retrieval baseline, then compare searches and concurrent requests in shadow mode | Running RAG |
| `prepare_reranker_evaluation.py` | Prepare frozen candidate documents from saved experiment predictions for CPU evaluation | None; requires local experiment run outputs |
| `export_contract_schema.py` | Export JSON schemas from the Python contracts | None |
| `generate_examples.py` | Generate 3,000 executable templates from pinned metadata | None |
| `refresh_fred_catalog.py` | Explicitly refresh the 1,000-series metadata catalog | FRED key, loaded with `--env-file .env` |
| `evaluate_baseline.py` | Grounding development evaluation; `--live-retrieval` checks retrieval too | None unless live retrieval enabled |
| `evaluate_golden.py` | Frozen raw-text live evaluation; reports errors/abstentions separately and never rewrites sentences or labels | Unauthenticated local API, active ready trained RAG reranker, backend Jev/FRED credentials |

The selector/verdict jobs are retired; use [Git recovery](../docs/research/retired-models.md)
to reproduce those historical experiments. The MiniLM training workflow remains
under `experiments/harel/semantic-grounding-2026-10/`.

Run the golden evaluator as a module from the root, using an explicit reference
date and a new output path, for example:

```powershell
uv run --project services/api --locked python -m scripts.evaluate_golden --reference-date 2026-10-18 --output artifacts/golden-evaluation.json
```

That date reproduces the documented comparison context; choose and record the
intended context for a new evaluation. See the [golden evaluation guide](../golden_dataset/README.md#evaluate-the-live-application-without-changing-labels)
for prerequisites and score meanings.
The evaluator now calls the production Jev argument path; its October parser
scores describe the old parser. It abstains on multiple or uncertain statements or links that cannot be evaluated as a single sentence.

## Preparation tools

`freeze_preparation_evaluation.py` reads the original diagnosis evidence and protects existing freezes. `generate_preparation_fixtures.py` and `generate_discussion_preparation_fixtures.py` author controlled test material. Treat generated fixtures as reviewed inputs.

`evaluate_preparation_live.py`, `evaluate_preparation_integrated.py` and `evaluate_preparation_legacy_baselines.py` are explicit evaluation entry points. The last targets the original application image. The absence of a Python importer is expected for a command-line tool. Keep original admission and provider budgets associated with their own runs.

## Discussion trace export and runtime artifact boundary

The browser's owner export contains the original discussion. To prepare a
separate metadata-only trace without running providers:

```powershell
uv run --project services/api --locked python scripts/export_discussion_trace.py path/to/job.json --output artifacts/NEW-trace.json
```

The exporter validates the public `DiscussionJob`, replaces user-defined source
and statement IDs with local aliases, and omits text, author labels, narratives,
citations, quotes, URLs, explanations and arbitrary metadata. It retains allowed
statuses, known catalog series, valid dates, factual/ERE statuses and role token
counts. Known model/code names are allowlisted; other values become SHA-256
fingerprints. Usage covers reported role tokens only; it is not the private
cumulative job ledger or an invoice. Existing output files and the input are
never overwritten. Invalid-input errors do not print payloads. Dates, series and
fingerprints can still be identifying metadata: review before sharing; this is
not an anonymity guarantee or independent semantic review.

Runtime Dockerfiles copy package metadata/source, and test targets explicitly
copy development examples/labels. `audit_runtime_artifacts.py` is mounted
read-only outside `/app` and run inside the built runtime image with network
disabled. It checks first-party file paths for accidental test, evaluation,
golden, experiment or credential payloads, and verifies the selected component's
entrypoint exists. Installed third-party `.venv` files are excluded. CI runs it
for API, RAG, ERE and ML runtime images. This complements source import-boundary
tests; neither check certifies model independence or model quality.

## Phase 6 diagnostic reproduction

`evaluate_phase6_live.py --allow-live --case ... --output <record-directory>`
retains each Jev attempt, bounded to six sessions / 192 calls. Do not repeat the
exhausted December 1 batch. `evaluate_phase6_reports.py --allow-live --evidence
<phase6-directory> --output <new-agent-generation-directory> --ledger <existing-ledger>`
generates Claim/case reports from those records, preserving the existing dollar
ledger and counting prior agent-generation directories. Both require separately
authorized remaining allowance; neither is a runtime fallback. See the
[batch record](../docs/milestones/ms4/documents/PHASE6_LIVE_VALIDATION_BATCH.md).

## Phase 7 worker timing

`benchmark_phase7_workers.py --variant before|after --output <new-directory>`
uses recorded Phase 6 outcomes with actual API routes, SQLite and durable workers.
Run in the locked API test image with network disabled; timings isolate worker
overhead, not live provider speed or browser rendering. The baseline driver
reproduces the `06bcd20` polling policy; worker-loop regression tests separately
exercise the actual CLI and Claim polling loop.

`--allow-live --ledger <original-populated-ledger>` enables only the explicitly
declared [Phase 7 batch](../docs/milestones/ms4/documents/PHASE7_LIVE_VALIDATION_BATCH.md),
using `live-before` and `live-after` directories under the same evidence root.
Do not repeat the completed four-session batch. Results, blocked reservations,
provider usage and failures are retained; this script never changes user sessions
or production settings. See the [report](../docs/milestones/ms4/documents/PHASE7_LATENCY_REPORT.md).
