# Training containers and environment cleanup

Prepared October 18, 2026. Owner: Harel. Branch: `ms2/harel-training-containers`.

Integration update: the training branch is now combined with Martin's golden
evaluation and joint-review record. The original JSON evidence remains unchanged;
the branch-separation limitation below describes the original validation time.
See the [current completion plan](../../completion-plan-2026-10-18.md) for combined status.

This work provides a separate, locked CPU environment and Docker job for training
only the selected MiniLM reranker. It removes the unused root environment
placeholder and obsolete Makefile model targets. Runtime services continue using
their existing separate environments and Compose topology.

See the [training guide](../../../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
for commands, dependency boundaries, pinned models, data guards, output handling
and export. Historical experiments, labels, reviewed weights and release assets
are preserved. No model is automatically promoted.

## Observed validation

The implementation was tested at `1160ae6909b0dda8ed83767f35b954f9c597a359`.
Subsequent branch changes document the results and refine CI path triggers;
runtime/training implementation files are unchanged. Exact hashes, service
identities and results are in [training-containers.json](training-containers.json).

| Check | Observed result |
|---|---|
| Existing API/RAG/ML locks plus new training lock | All four passed `uv lock --check --offline`; root-placeholder warnings removed |
| Training boundary tests | 7 passed in the training container with `--network none`; no model download |
| Exporter tests | 6 passed, including historical manifests, standalone compatibility, changed weights and incomplete-run refusal |
| Real CPU training | Four queries, 20 positive/negative pairs, three epochs and six optimizer steps; parameter hashes changed |
| Offline execution | Repeated using the pinned-model cache, `--local-files-only` and `--network none`; completed successfully |
| Export and load | New diagnostic `cross-encoder-e14b9069d9277be1` artifact exported, marked `smoke`, validated and loaded offline in the existing RAG test image; five finite scores and input/candidate preservation |
| Selected release | Original weights/manifest SHA-256 unchanged; production remains `cross-encoder-16cd8f0835fdc919` |
| Clean Git checkout | Detached worktree with no tracked/untracked changes; released ZIP and all model-file hashes verified after extraction |
| Fresh index/startup | Separate Compose project, images, network and volumes; index rebuilt in 316.822 seconds; ingestion exited 0; API, RAG and web healthy |
| Live application through isolated Nginx | 13 comparisons, six amount claims and three abstentions passed; calculation smoke passed; nine real-data time checks passed |
| Actual reranking in fresh stack | Selected production model active; all five candidates `applied`; `PAYNSA` first |

A fresh worktree exposed a frontend Git-attribute issue: a broad text rule made
25 PNG/font files appear modified even though their bytes matched Git. Explicit
PNG/WOFF2 binary attributes fixed this; all binary assets remain byte-identical.
Frozen training JSONL also has an explicit byte-preservation rule.

## Reproduction and isolation

Training commands are in the linked guide. Validation logs and full live responses
are local under ignored `artifacts/training-containers-2026-10-18/`; training
outputs are under ignored `artifacts/training-runs/`. The versioned JSON records
small summaries and hashes rather than weights or credentials.

Clean-checkout validation used a separate detached worktree and Compose project
`antagonist-training-acceptance`. A temporary override assigned unique image names
and removed all host port bindings. Client checks ran inside its API container
against `http://web:8080`; RAG checks used its internal service address. The live
stack's ports and storage were not reused.

The clean checkout restored the existing released ZIP from a hash-verified local
copy. Its separate Hugging Face cache was seeded by copying only the embedding
model hub cache from the live volume mounted read-only. A new Chroma volume was
created and completely rebuilt. The ignored credential file was supplied to
Compose externally; no key was committed, logged or baked into an image.

After capturing results, the isolated containers, network, volumes and acceptance
worktree were removed. Original-stack readiness was rechecked successfully.
The separate training cache and ignored diagnostic outputs remain available.

## Limits and integration

- The real smoke run validates training/export/loading. Full 1,430-query CPU
  retraining was not rerun and no quality improvement or model promotion is claimed.
- This is a clean source checkout on Harel's machine with warmed model cache,
  not a cold download/install on a new machine. Martin's existing machine record
  remains separate evidence.
- Restart/index-reuse and deliberate failure-injection acceptance remain Martin's
  separate workstream; healthy startup does not mark those tasks complete.
- The original CUDA experiment and its results are retained. This CPU workflow
  does not promise byte-identical reproduction of the original GPU weights.
- This branch starts at `cffc002`. Martin's newer main commits are not merged or
  overwritten here. Merge both histories after his work is ready and validate
  the combined candidate. Main and the selected model release are not updated
  by this training work.
