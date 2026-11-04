# experiments/harel

Harel's dated investigations and their original results. Current proposed task
allocation is in the [MS3 draft](../../docs/milestones/ms3/PLAN_ms3_v2.md):
Harel and Martin share non-cloud work; this personal folder does not assign
exclusive ownership of model or frontend implementation.

## Current research direction

Harel paused single-claim tuning on November 4. The
[frozen working baseline](SINGLE_CLAIM_BASELINE.md) preserves v3 comparisons and
v4 layer diagnostics without selecting a production replacement. The isolated
[argument decomposition experiment](argument-decomposition-2026-11-04/README.md) now
extracts multiple statements and asserted reasoning links on a frozen 50-example
golden set. The [follow-up](argument-decomposition-v2-2026-11-04/README.md) improves the original
strict graph score to 47/49 and adds reserved edge tests and native schema handoff.
The selected refined pipeline was subsequently promoted into `ml/` and the API;
see the [current flow](../../docs/architecture/argument-verification-flow.md) and
[integration evidence](../../docs/milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md).
The experiment records below preserve their original isolated-run scope and
limitations. Their scores are not a new independent production benchmark.

## Recorded investigations

- [Live FRED handoff, November 4](argument-fred-handoff-2026-11-04/README.md):
  144 eligible saved Jev schemas through the unchanged observation client and
  verifier; independent arithmetic and recorded replay agree. Informed the later
  [production integration plan](../../docs/milestones/ms3/JEV_INTEGRATION_PLAN.md).

- [Multi-claim improvements and native schema handoff, November 4](argument-decomposition-v2-2026-11-04/README.md):
  50 added edge cases, reserved evaluation, multiple extraction variants, actual
  RAG/reranker and per-statement Jev schema construction. Includes unresolved
  failures and a separate natural-language metric probe; no production integration.

- [Argument decomposition, November 4](argument-decomposition-2026-11-04/README.md):
  50 new golden examples; raw and supplied-span Jev runs, offline native schema
  handoff, preserved failures and exact API evidence.

- [Jev interpretation and execution boundaries, November 4](jev-grounding-v4-2026-11-04/README.md):
  separate model selections, native schema construction and eligibility; reuse
  existing contracts and operation definitions. The richer prompt regresses on
  natural wording; preserves that result and an offline replay of v3 responses.
- [Jev extraction and schema fixes, November 4](jev-grounding-v3-2026-11-04/README.md):
  complete-date choices, signed amounts, consistent calculations and a two-call
  definition check. Includes catalog regression, new stress cases and remaining
  baseline/fallback limitations; no application integration.
- [Jev catalog and extraction follow-up, November 4](jev-grounding-v2-2026-11-04/README.md):
  model date/amount extraction, actual 1,000-series retrieval and trained reranking,
  full-representation comparisons and a measured grounder-first fallback. Includes
  reserved synthetic evaluation and preserved failures; no application integration.
- [Jev single-claim grounding, November 4](jev-grounding-2026-11-04/README.md):
  isolated live API comparison against the current grounder on the existing
  30-case regression set and 30 new paraphrases. Includes frozen prompts,
  case-level evidence, latency and limits; no application integration.
- [Semantic grounding models, October 17](semantic-grounding-2026-10/README.md):
  retrieval/reranking and claim-understanding experiments, source-text diagnostics
  and downstream verification checks. A's selected MiniLM checkpoint now
  [actively reranks RAG candidates](../../docs/milestones/ms2/reranker-active.md);
  the [shadow integration](../../docs/milestones/ms2/reranker-shadow.md) is its
  historical predecessor. Broader semantic selection is not established.
- [Reranker-only CPU training](semantic-grounding-2026-10/TRAINING.md): the existing
  locked workflow for a new model A run; export and promotion remain separate.
- [Golden grounding experiment, October 18](golden-grounding-2026-10-18/README.md):
  standalone development results. Its reviewed compositional capabilities were
  [later integrated into production](../../golden_dataset/integration-report-2026-10-18.md);
  the sandbox score and production run remain separate records.

The original MS2 questions included EXP-002 (selector versus retrieval), EXP-003
(synthetic-to-natural generalization) and D04 baseline/feature choices. Those IDs
are historical traceability, not current assignments.

Reusable export/inference code lives in `ml/` and `services/rag_api/`; production
never imports this sandbox. B/C/D and automatic-selection stress adapters remain
experiments. Publishing their source/results does not enable them in the app.
