# Harel — workstream

> **TODO — Milestone 2** · WP1, WP5, WP7 (+ integration coordination)

GitHub/repository setup, contracts coordination, model generation/training/evaluation/inference adapter, and the new frontend/UI. Record handoffs: model bundle → API; UI ↔ API contract.

## October 17 model handoff

Implemented the [A/B/C/D experiments](../../experiments/harel/semantic-grounding-2026-10/README.md)
and [A's shadow integration](../milestones/ms2/reranker-shadow.md). The reusable
export lives in `ml/src/antagonist_ml/training/export_reranker.py`; runtime inference
lives in `services/rag_api/reranker.py`. Relevant tests are under `tests/unit/`,
`tests/ml/` and `tests/integration/`; validation commands are under `scripts/`.

The committed application defaults to off. Local shadow operation is validated;
automatic selection is not enabled. Next model work is independent reviewed
evaluation of retrieval, interpretation and abstentions before any active-mode
proposal. B/C/D remain experimental. Martin reviews retrieval semantics and Pam
reviews operation; neither sign-off is implied by publication to `main`.
