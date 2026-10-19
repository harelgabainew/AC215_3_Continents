# Local model artifacts

Only RAG mounts this ignored generated-output directory, read-only. The current
application loads `series-reranker-v1/`: complete MiniLM weights, tokenizer,
configuration and hash manifest. The analysis API no longer mounts artifacts.

```powershell
uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run experiments/harel/semantic-grounding-2026-10/runs/retrieval
```

A fresh checkout can restore the selected model from the private release using
the [checksum-verified handoff](../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
Retraining is not required. The export command above is for an existing completed
training run; see [setup and rollback](../services/rag_api/README.md#candidate-reranker).
Exports refuse overwrite. Missing or invalid weights leave ordinary retrieval
available with explicit fallback status. Check `/ready.reranker`.

Old `series-selector-v1/` and `verdict-v1/` outputs may remain locally for recovery,
but no current service loads them. Their source, datasets and commands are
preserved at `60acff1`; see [retired models](../docs/research/retired-models.md).
`reranker-validation/` contains local before/after reports and test logs.
Sanitized release evidence is tracked in
[MS2 evidence](../docs/milestones/ms2/evidence/README.md). Runtime observation
histories are not persisted here. The selected inference bundle is distributed
through the private release; other training outputs remain local.
