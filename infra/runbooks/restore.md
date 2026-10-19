# Index and model recovery

The repository stores pinned metadata, policies, code and training evidence.
Chroma vectors, downloaded encoders and trained model artifacts are generated
state. Normal live analysis does not persist observation histories.

For Chroma, follow the [RAG startup/rebuild procedure](../../services/rag_api/README.md).
Stop the RAG process before another ingestion process opens the same embedded
store. Ingestion from committed metadata needs no FRED key, but the initial
encoder download needs network access. Index identities include metadata and
policy fingerprints; a changed identity selects a separate collection.

For the selected MiniLM runtime model, restore the existing private release using
the [checksum-verified handoff instructions](../../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
Retraining is not required. Exporting a different completed run is a separate
[development operation](../../services/rag_api/README.md#candidate-reranker). Exports
are immutable and include all weights/tokenizer/configuration hashes. Recreate
RAG and check availability and active mode. Missing weights preserve retrieval;
`RERANKER_MODE=off` disables loading. This does not rebuild or delete Chroma.
No checkpoint is automatically downloaded at startup.

The retired selector/verdict source and data are preserved at `60acff1`;
use the [separate-checkout recovery instructions](../../docs/research/retired-models.md).
Their old local artifacts are not used by the current API.

The previous frontend is recoverable from `a9f62a7:apps/web-legacy`. Inspect or
recover individual files with Git; avoid overwriting unrelated current work.

These are recovery entry points, not evidence of a completed disaster-recovery
rehearsal. Independent verification remains with the runtime/data/model workstreams.
