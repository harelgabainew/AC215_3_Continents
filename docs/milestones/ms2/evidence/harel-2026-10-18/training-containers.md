# Training containers and environment cleanup

Prepared October 18, 2026. Owner: Harel. Branch: `ms2/harel-training-containers`.

This work provides a separate, locked CPU environment and Docker job for training
only the selected MiniLM reranker. It removes the unused root environment
placeholder and obsolete Makefile model targets. Runtime services continue using
their existing separate environments and Compose topology.

See the [training guide](../../../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
for commands, dependency boundaries, pinned models, data guards, output handling
and export. Historical experiments, labels, reviewed weights and release assets
are preserved. No model is automatically promoted.

Validation is being completed on this branch. Final observed results and the
clean-checkout acceptance limitations will be recorded here before publication.
