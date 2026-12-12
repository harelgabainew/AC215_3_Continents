# Developer and validation commands

MS5 release helpers: `wait_release_deployments.py` carries changes forward from
the last successful GKE release, dispatches missing current-main dependencies,
and waits for exact-commit CI and
applicable Cloud Run deploys; `run_reranker_pipeline.py` submits/resumes the deployed
full Vertex specification; `sync_gke_reranker.py` verifies confirmed publication
and the actual loaded GKE model. See the [runbook](../infra/runbooks/ms5-release-automation.md).

`check_ms4_compose.py` renders the full local submission profile with placeholder
credentials, checks its service/feature/credential-mount/port boundaries, and
performs no provider calls. Run `just check-ms4-compose`; full CI runs it too.

Phase 5 adds `review_phase5_offline.py` for controlled case/coverage review and
`evaluate_phase5_live.py` for explicitly opted-in, bounded local API/provider
validation. The latter requires `--allow-live`, a budget ledger and a new output
directory; it does not replace independent evaluation. Preserve ledger history,
avoid ordinary workers competing with its operator, and restore them afterward.
See the [Option A validation record](../docs/milestones/ms4/documents/PHASE5_OPTION_A_IMPLEMENTATION.md)
for the exact scope, observed failures and remaining limits.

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
| `archive/ms2/smoke_grounding_time.py` | Historical regex-grounding diagnostics; current top-level filename exits with migration guidance | Use its original checkout |
| `archive/ms2/smoke_calculations.py` | Historical MS2 calculation/grammar smoke; use `smoke_arguments.py` for the current pipeline | Use its original checkout |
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
scores remain historical, not current accuracy. Multiple/uncertain statements or
links abstain rather than being graded as one decided sentence.

The standard HTTP smoke/evaluation helpers do not attach Firebase user tokens
or Cloud Run identity tokens. Their default URLs target local unauthenticated
Compose services, not the protected hosted deployment. For cloud checks use the
component testers and their authentication prerequisites; the
[November 11 cloud record](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records executed checks separately. No smoke command alone establishes a result.

Live smoke scripts can save recorded evidence with `--output`. Such files are
test records, never application fallback data. `export_ms2_evidence.py` is a
comment-only historical scaffold and does not export anything. New argument smoke
commands are implemented. The offline ERE snapshot/select entrypoint is a package
module, `antagonist_ml.ere.runner`, rather than a top-level script; its
[locked commands](../ml/README.md#offline-ere-pilot) use `--project ml --extra ere`.
Snapshot acquisition needs FRED access; selection consumes a hash-checked local
snapshot without network access. Choose fresh output directories for immutable
runs. Do not use the API environment for these scientific dependencies.

The [ERE integration plan](../docs/milestones/ms3/ERE_INTEGRATION_PLAN.md) still
describes remaining held-out evaluation and forecasting work. The offline command
prepares the bundle; the optional report service and application adapter expose
compatible diagnostics. See the [stage 3 record](../docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
for application validation and the earlier stage records for their original scope.
The implemented [Vertex AI wrapper](../services/ere/vertexpipeline/README.md)
now runs snapshot → select → validate and writes candidate bundles to Cloud
Storage; promotion to the report service is a separate `bundleRun` setting.
November 11 evidence records one successful pipeline and deployment, not
held-out ERE quality or trained-reranker cloud inference (`RERANKER_MODE=off`).

The reranker helpers use only Python's standard library. Checkpoint export is a
separate `antagonist_ml.training.export_reranker` module. See the
[reranker report](../docs/milestones/ms2/reranker-active.md)
for exact commands, required local files and before/after ordering.

MS2 parser-specific `smoke_grounding_time.py` and `smoke_calculations.py` are
retired with actionable replacement messages; originals are in `archive/ms2/`.
`evaluate_baseline.py` explicitly evaluates the test-only MS2 reference grounder.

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
