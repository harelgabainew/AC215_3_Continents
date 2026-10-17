# ml — generation, training, evaluation, inference

The main model target is now **SUPPORTED / REFUTED / NO_CONCLUSION / OUT_OF_SCOPE**.
The new decision-tree verdict classifier trains on 1,206 synthetic evidence cases
and runs in shadow mode; the deterministic verifier remains authoritative.
See [the verdict model report](../docs/milestones/ms2/verdict-model.md) for limits,
metrics and `train-verdict` commands. The earlier series selector described below
is a separate upstream helper, not the verdict classifier.

Current implementation: [288 labeled synthetic cases](data/training/README.md), grouped splits, a trained linear series selector over frozen embeddings, portable JSON inference, and a training Docker image. The model covers UNRATE, PAYEMS, CPIAUCSL and rejection. The original [1,000-series templates](data/examples/README.md) and [30 development cases](data/evaluation/README.md) remain separate.

`inference/grounding.py` combines optional model selection with closed date/operator rules. Rules alone remain available. See [measured results and commands](../docs/milestones/ms2/calculations-and-selector.md).

Owner: Harel; Martin reviews source semantics and Pam reviews runtime packaging. Implementation is present; team sign-off and independent human evaluation remain pending.

Offline training job plus an inference loader that the API imports. Training never runs on app startup or on a request.

`training/export_reranker.py` also exports the frozen neural cross-encoder
experiment into a versioned runtime artifact. Its inference lives in
`services/rag_api/reranker.py`, where the transformer dependencies already exist.
It runs only in optional shadow mode: no automatic series selection or new
verdict behavior. See [setup](../services/rag_api/README.md#optional-shadow-reranker)
and [validation](../docs/milestones/ms2/reranker-shadow.md).

**Implemented:** independent numerical labels checked against the verifier; synthetic origin and grouped split audits; logistic regression with validation-only model/threshold selection; raw semantic retrieval comparison; artifact/feature/data hashes and runtime loader; offline export-parity tests and live API smoke checks.

**Still needed:** human-reviewed and naturally sourced evaluation, broader independent language coverage, additional trained labels, and team review. Synthetic holdout results are not a golden-set or general-language accuracy claim.

```powershell
uv run --project services/api --locked --env-file .env python scripts/build_training_dataset.py
uv run --project ml --locked --extra training python -m antagonist_ml.training.train
uv run --project services/api --locked python -m antagonist_ml.evaluation.evaluate
```

Generation is optional: the small source-backed dataset is checked into `ml/data/training/`. Regenerating it may change evidence and labels when FRED revises values; train a new artifact afterward. Both training and inference use the RAG `/embed` endpoint with the same pinned normalized subject embeddings. Model softmax scores are uncalibrated selection scores, never verdict confidence.

**Future milestone:** production V1 structured parser, learned retriever and active reranker-based grounding (FUT-001), claim–evidence relation and aggregation models, calibrated confidence (FUT-007). The current shadow reranker is an evaluation integration, not completion of those capabilities.
