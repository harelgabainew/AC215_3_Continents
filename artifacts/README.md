# Local model artifacts

This directory holds generated model JSON, cross-encoder weights/tokenizers,
feature caches and evaluation runs.
These outputs are ignored by Git; a fresh checkout must train/export the required
artifact before enabling its model. The API and RAG mount this directory read-only.

| Output | Purpose | Reproduce from the repository root |
|---|---|---|
| `verdict-v1/model.json`, `evaluation.json` | Four-class decision-tree verdict baseline, shadow mode | `docker compose --profile training run --build --rm train-verdict` |
| `series-selector-v1/model.json`, `evaluation.json` | Optional logistic-regression series selector | Start `rag_api`, then `docker compose --profile training run --build --rm train` |
| `series-reranker-v1/` | Frozen cross-encoder checkpoint and hash manifest; optional RAG shadow scoring | `uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run experiments/harel/semantic-grounding-2026-10/runs/retrieval` |

These models have been trained and tested locally. RAG mounts the cross-encoder
artifact read-only and verifies every declared file. Its source experiment must
be reproduced before export on a fresh checkout; see the [RAG setup](../services/rag_api/README.md#optional-shadow-reranker).
Exports are immutable; choose a new directory for a new version. An interrupted
export has no valid manifest and cannot load. Small, sanitized evaluation
reports and recorded HTTP responses are tracked under
[`docs/milestones/ms2/evidence`](../docs/milestones/ms2/evidence/README.md).
Training data and provenance live in [`ml/data/training`](../ml/data/training/README.md).
Runtime observation histories are not stored here. Model distribution/storage
beyond reproducible local training still requires the team's D06 decision.
