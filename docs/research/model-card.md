# Model card: active MiniLM candidate reranker

Original model-card owner: Harel; model release dated October 18, 2026.
Evidence navigation reconciled November 4 without new model measurements.
Independent human review and broader generalization remain unfinished.

**November 12 deployment reconciliation:** local Compose supports active loading
of this released checkpoint, but the
[November 11 cloud deployment](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
runs RAG with `RERANKER_MODE=off` and no trained weights in its image.
The cloud factual result is not evidence of MiniLM inference.
The separate [Vertex/W&B experiment](../../experiments/pam/reranker-vertex-ai/README.md)
records six completed CPU/T4 training runs and ranking comparisons on reused
development queries. Those checkpoints are not promoted; this released model
card and its original measurements are unchanged. The succeeded Vertex ERE
selection pipeline is a different model/workflow.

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

The [early raw-text golden evaluation](evaluation-report.md#october-18-joint-review-and-raw-text-application-evaluation)
is an archived pre-integration baseline: one correct decided claim and 173
interpretation abstentions across 174 original sentences. Later
[compositional integration](../../golden_dataset/integration-report-2026-10-18.md)
recorded 163/174; the [October 20 check](../../README.md#latest-command-check-october-20-2026)
recorded 159/174 with four HTTP 503 errors. These measure reused full-pipeline
coverage, not reranker top-1 accuracy or untouched generalization. The selected
runtime weights remained unchanged through those application changes. A separate [locked CPU
training workflow](../../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
passed diagnostic short training/export/loading checks; that smoke model was
not promoted and establishes no new quality gain.

The [logistic selector and verdict tree](retired-models.md) are removed from the
application and preserved in Git history. Experimental B (retriever), C
(extraction) and D (eligibility/ambiguity) remain outside production. The
[experiment report](../../experiments/harel/semantic-grounding-2026-10/README.md)
records their actual results and failures.

Use the [versioned model handoff](../milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md)
for released-checkpoint access as an alternative to local reproduction.

Jev1.14.0 is now the external structured extractor; its selected prompts/compiler
and [integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md)
are separate from this MiniLM card. Jev was not trained by the project, and fresh
independent extraction acceptance remains open. The separate ERE pilot now has
[frozen histories, fitted predictor selection and notebook parity](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md),
an internal report service and [application/UI attachment](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).
It serves in-sample monthly CPI-growth → unemployment-level context, with no
held-out forecast score, calibrated uncertainty or causal finding. This MiniLM
card does not describe that model. [Martin's review handoff](../milestones/ms3/ERE_MARTIN_REVIEW.md)
explains its method, artifacts, supported profile and outstanding review.
