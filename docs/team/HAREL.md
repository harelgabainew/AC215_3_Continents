# Harel — workstream

> **TODO — Milestone 2** · WP1, WP5, WP7 (+ integration coordination)

GitHub/repository setup, contracts coordination, model generation/training/evaluation/inference adapter, and the new frontend/UI. Record handoffs: model bundle → API; UI ↔ API contract.

## October 18 model handoff

Removed the logistic selector and verdict tree; integrated MiniLM into active
RAG ordering with an explicit dollar-basis guard and contract v0.7.0 provenance.
The deterministic grounder/verifier remain. Export lives in
`ml/src/antagonist_ml/training/export_reranker.py`; runtime and policy live in
`services/rag_api/reranker.py` and `ranking_policy.py`. No production code imports
experiments. Source-separated tests and limits are in the
[release report](../milestones/ms2/reranker-active.md).

Next: independent human-reviewed retrieval/grounding evaluation, broader safe
wording coverage and Martin/Pam review. Ordering is active; automatic semantic
series selection is not. Unreviewed synonyms formerly handled by the selector
may now abstain. B/C/D remain experimental, and publication does not imply
milestone acceptance.
