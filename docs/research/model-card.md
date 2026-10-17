# Model card — implemented pilots and shadow reranker

Owner: Harel. Updated October 17, 2026. This index links the detailed model records;
independent human review and broader generalization remain unfinished.

| Model | Intended use and current authority | Detailed record |
|---|---|---|
| Logistic-regression series selector | Optional guarded choice among UNRATE/PAYEMS/CPIAUCSL; not a truth classifier | [Selector pilot](../milestones/ms2/calculations-and-selector.md) |
| Decision-tree verdict classifier | Optional four-class shadow prediction over structured features; verifier stays authoritative | [Verdict pilot](../milestones/ms2/verdict-model.md) |
| Fine-tuned MiniLM cross-encoder, experiment A | CPU shadow ranking of at most five candidate documents; cannot select a series or change a verdict | [Experiment](../../experiments/harel/semantic-grounding-2026-10/README.md) and [integration](../milestones/ms2/reranker-shadow.md) |

The cross-encoder was fine-tuned from `cross-encoder/ms-marco-MiniLM-L6-v2` with
binary cross-entropy, three epochs and seed 42. Its exported artifact identifies
the checkpoint as `cross-encoder-16cd8f0835fdc919`; the manifest records file
hashes, source revisions, training provenance and catalog/document compatibility.
Weights are generated locally and not committed. See [export and operation](../../services/rag_api/README.md#optional-shadow-reranker).

The frozen EmbeddingGemma encoder remains the retrieval baseline, not a model
trained by this project. Experimental B (retriever), C (extraction) and D
(eligibility/ambiguity) remain outside the application. Scores from the selector
or reranker are not calibrated probabilities that a claim is true. Reordering
candidates cannot recover an absent series or make an incorrect interpretation safe.
