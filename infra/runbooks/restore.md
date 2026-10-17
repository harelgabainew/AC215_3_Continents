# Index and model recovery

The repository stores pinned metadata, policies, code and training evidence.
Chroma vectors, downloaded encoders and trained model artifacts are generated
state. Normal live analysis does not persist observation histories.

For Chroma, follow the [RAG startup/rebuild procedure](../../services/rag_api/README.md).
Stop the RAG process before another ingestion process opens the same embedded
store. Ingestion from committed metadata needs no FRED key, but the initial
encoder download needs network access. Index identities include metadata and
policy fingerprints; a changed identity selects a separate collection.

For optional models, use the [root training instructions](../../README.md#train-and-enable-the-verdict-model).
Training writes under `artifacts/`; configure the corresponding server-side path
and restart the API. Missing or incompatible configured artifacts fail readiness.
There is no automatic model download, and no observation snapshot to restore.

The previous frontend is recoverable from `a9f62a7:apps/web-legacy`. Inspect or
recover individual files with Git; avoid overwriting unrelated current work.

These are recovery entry points, not evidence of a completed disaster-recovery
rehearsal. Independent verification remains with the runtime/data/model workstreams.
