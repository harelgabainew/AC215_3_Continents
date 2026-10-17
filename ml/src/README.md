# ml/src

Owner: Harel. Implemented modules and future scaffolds coexist here.

`src/` layout with one installed package: **`antagonist_ml`** (decision [D08](../../docs/decisions/D08-python-package-naming.md)). Imports look like `from antagonist_ml import ...`; never `from src ...`.

| Implemented area | Responsibility |
|---|---|
| `inference/grounding.py`, `time_resolution.py` | Conservative claim interpretation and reference-time/relative-date resolution |
| `inference/loader.py`, `features.py`, `verdict.py` | Load compatible selector/verdict artifacts and run portable inference |
| `training/train.py`, `train_verdict.py` | Reproducible selector and verdict training/export jobs |
| `training/export_reranker.py` | Export a frozen cross-encoder checkpoint with file hashes; no training on startup |
| `data/`, `evaluation/`, `catalog.py`, `examples.py`, `periods.py` | Dataset/split utilities, evaluation and shared catalog/period definitions |

The reranker's runtime loader lives in `services/rag_api/reranker.py`, alongside
the existing transformer dependencies. Production code never imports
`experiments/`. Remaining comment-only files still carry their TODO markers;
they are not additional implemented capabilities. See [the model guide](../README.md)
and [shadow validation](../../docs/milestones/ms2/reranker-shadow.md).
