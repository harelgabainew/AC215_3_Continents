# experiments/harel

Harel's dated investigations and their original results. Current proposed task
allocation is in the [MS3 draft](../../docs/milestones/ms3/PLAN_ms3_v2.md):
Harel and Martin share non-cloud work; this personal folder does not assign
exclusive ownership of model or frontend implementation.

## Recorded investigations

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
