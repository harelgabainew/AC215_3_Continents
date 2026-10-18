# Model card: active MiniLM candidate reranker

Owner: Harel. Updated October 18, 2026. Independent human review and broader
generalization remain unfinished.

The project's remaining fine-tuned runtime model is the cross-encoder from
experiment A. It scores query/metadata pairs and reorders at most five retrieved
candidates inside RAG. It neither grounds an unreviewed subject nor predicts
the claim's verdict. The frozen EmbeddingGemma encoder remains necessary for
retrieval and was not trained by this project.

MiniLM was fine-tuned from `cross-encoder/ms-marco-MiniLM-L6-v2` with binary
cross-entropy, three epochs and seed 42. The exported checkpoint is
`cross-encoder-16cd8f0835fdc919`; its manifest records file hashes, source
revisions and training/catalog/document compatibility. Weights are generated
locally, not committed. No retraining accompanied this release.

Runtime policy `preserve-rules-dollar-basis-v2` preserves exact-ID/alias priority,
ties and the unscored tail, and constrains explicit real/nominal dollar wording.
It is versioned separately from the original policy recorded in the immutable
checkpoint manifest. Missing weights/errors/contention produce explicit
retrieval fallback. See [setup](../../services/rag_api/README.md#candidate-reranker).

The [release report](../milestones/ms2/reranker-active.md) separates improvements,
regressions, source groups and reused development data. Official-release ranking
still weakens slightly. Scores are uncalibrated relevance logits, never truth
probabilities. Reordering cannot recover a candidate missing from retrieval.

The [logistic selector and verdict tree](retired-models.md) are removed from the
application and preserved in Git history. Experimental B (retriever), C
(extraction) and D (eligibility/ambiguity) remain outside production. The
[experiment report](../../experiments/harel/semantic-grounding-2026-10/README.md)
records their actual results and failures.
