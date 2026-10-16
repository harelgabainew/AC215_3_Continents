# Local model artifacts

This directory holds generated model JSON, feature caches and evaluation runs.
These outputs are ignored by Git; a fresh checkout must run training before
enabling either model path. The API mounts this directory read-only.

| Output | Purpose | Reproduce from the repository root |
|---|---|---|
| `verdict-v1/model.json`, `evaluation.json` | Four-class decision-tree verdict baseline, shadow mode | `docker compose --profile training run --build --rm train-verdict` |
| `series-selector-v1/model.json`, `evaluation.json` | Optional logistic-regression series selector | Start `rag_api`, then `docker compose --profile training run --build --rm train` |

Both models have been trained and tested locally. Small, sanitized evaluation
reports and recorded HTTP responses are tracked under
[`docs/milestones/ms2/evidence`](../docs/milestones/ms2/evidence/README.md).
Training data and provenance live in [`ml/data/training`](../ml/data/training/README.md).
Runtime observation histories are not stored here. Model distribution/storage
beyond reproducible local training still requires the team's D06 decision.
