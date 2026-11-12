# Developer and validation commands

Run commands from the repository root. Python commands that import project
packages use `uv run --project services/api --locked python scripts/<name>.py`,
unless a module invocation is specified below. The [justfile](../justfile)
provides shortcuts for common local runtime and validation commands.

| Script | Purpose | External access |
|---|---|---|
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
