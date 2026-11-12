# Local model artifacts

In local Compose, RAG mounts this ignored generated-output directory read-only.
With compatible weights restored and reranking enabled, it loads
`series-reranker-v1/`: complete MiniLM weights, tokenizer, configuration and hash
manifest. The optional ERE profile separately mounts one selection subdirectory
read-only, not the whole directory. The analysis API does not mount artifacts.

The [November 11 cloud deployment](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
used `RERANKER_MODE=off`: its image contains the embedding model, not the selected
MiniLM weights. Cloud ERE instead mounts a manually promoted pipeline GCS
selection bundle; that successful pipeline and bundle-load event do not prove
independent artifact recovery.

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
[MS2 evidence](../docs/milestones/ms2/evidence/README.md). Live factual observation
requests do not persist histories here. Explicit offline ERE acquisition can write
seven frozen histories and a fitted selection report under
`ere/martin-pilot-2026-11-06/`; see the
[data inventory](../docs/data-inventory.md). Those are in-sample pilot artifacts,
not held-out forecasts or the separate cloud run's bundle. The selected reranker
inference bundle is distributed
through the private release; other training outputs remain local.
