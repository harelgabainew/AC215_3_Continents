# Local model artifacts

The [Compose configuration](../compose.yaml) gives RAG read-only access to local artifacts. The frozen ERE profile mounts its selected bundle separately. The [live profile](../compose.live.yaml) enables on-demand statistical context and sets reranking to shadow mode.

| Path under this directory | Purpose |
| --- | --- |
| `series-reranker-v1/` | Compatible local cross-encoder checkpoint, tokenizer, configuration and manifest |
| `ere/martin-pilot-2026-11-06/selection/` | Default local mount for the frozen pilot report |
| `training-runs/` | Local training output mapped to the training container's `/outputs` |

Use the [training guide](../experiments/README.md) for a new run. For an existing compatible checkpoint, follow the [RAG instructions](../services/rag_api/README.md#candidate-reranker) and check the `reranker` object in the readiness response. Check availability and effective ordering independently.

The hosted service consumes a [published Cloud Storage release](../services/rag_api/README.md#reranker-releases-from-cloud-storage). An ignored file on a developer machine cannot update it. See [promotion and rollback](../infra/runbooks/phase6-model-rollout.md) and [data recovery](../data/README.md).

[Earlier local exports](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/artifacts/README.md) retain their own restore instructions and measurements. The [retired classifiers](../docs/research/retired-models.md) are preserved in history.
