# experiments/harel

> **TODO — Milestone 2** · Owner: Harel · Workstream: model training/evaluation, frontend/UI

Expected MS2 investigations: EXP-002 (does a trained selector improve on retrieval?), EXP-003 (synthetic → natural generalization), and baseline/feature choices for D04. Record results in the tracker's experiment register.

## Completed investigations

- [Semantic grounding models, October 17, 2026](semantic-grounding-2026-10/README.md): trained retrieval/reranking and claim-understanding baselines, real FRED checks, source-text diagnostics and downstream verification tests. Results remain experimental; a reranker is promising, while broad natural-language generalization and safe automatic selection are not established.

A's frozen checkpoint now has an optional [shadow runtime integration](../../docs/milestones/ms2/reranker-shadow.md).
Reusable export/inference code lives in `ml/` and `services/rag_api/`; no runtime
imports this sandbox. B/C/D and all automatic-selection stress adapters remain
experiments. Publishing their source/results does not enable them in the app.
