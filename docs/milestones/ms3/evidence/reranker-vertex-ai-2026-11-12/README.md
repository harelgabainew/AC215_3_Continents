# Reranker training on Vertex AI with W&B: November 12, 2026

**Historical evidence · run by Pam · Vertex AI pipeline job `3861054446666514432`,
November 12, 2026 (UTC).** This record covers MS3 objective 1, advanced training
workflows. The code, pipeline, Pulumi stack and full instructions are in
[experiments/pam/reranker-vertex-ai](../../../../../experiments/pam/reranker-vertex-ai/README.md).
Nothing from this experiment is deployed; production keeps `series-reranker-v1`.

## MS3 requirement coverage

| MS3 objective | Evidence |
|---|---|
| Experiment tracking with W&B | Six runs in W&B project `reranker-vertex-ai`, grouped by the pipeline job ID. Each run logs its config, training curves, before/after metrics and a manifest/evaluation artifact. Screenshots are below; the exported run data is in [evidence/wandb](../../../../../experiments/pam/reranker-vertex-ai/evidence/wandb/3861054446666514432/) |
| Serverless training on Vertex AI, at least one run logged and reproducible | Vertex AI pipeline job `3861054446666514432`: six training tasks and a compare task, all succeeded. Runs are pinned by image digest, uv lock, data hash and seed 42 ([pipeline-job.json](../../../../../experiments/pam/reranker-vertex-ai/evidence/vertex/3861054446666514432/pipeline-job.json)) |
| Multi-GPU or distributed training, if applicable | Not applicable. One NVIDIA T4 trains this ~23M-parameter MiniLM cross-encoder in 1.5–2.6 minutes, so splitting it across GPUs would add overhead without a useful speed-up |

How to reproduce the runs and run the pipeline:
[reproduce the training runs](../../../../../experiments/pam/reranker-vertex-ai/README.md#1-reproduce-the-training-runs)
and [run the ML pipeline](../../../../../experiments/pam/reranker-vertex-ai/README.md#2-run-the-ml-pipeline).

## Runs

All six runs train Harel's reranker recipe and evaluate on the same 762 development
queries. Before training, top-1 accuracy is 0.8543.

| Run | Hardware | Epochs | Training time | Top-1 after |
|---|---|---|---|---|
| `cpu-3ep` | 8 vCPU | 3 | 47.0 min | 0.9121 |
| `cpu-6ep` | 8 vCPU | 6 | 94.3 min | 0.9160 |
| `cpu-3ep-repeat` | 8 vCPU | 3 | 52.1 min | 0.9121 |
| `gpu-3ep` | 1× T4 | 3 | 1.6 min | 0.9108 |
| `gpu-6ep` | 1× T4 | 6 | 2.6 min | 0.9160 |
| `gpu-3ep-repeat` | 1× T4 | 3 | 1.5 min | 0.9108 |

- Training raised top-1 accuracy by about 6 points in every run.
- Each repeat run ranked all 762 queries exactly as its original did.
- Six epochs fixed 3 (CPU) or 4 (GPU) more queries than three and broke none. This
  reaches 0.916, the ceiling set by the candidates the retriever supplies (hit@5).
- The T4 trained about 29× faster than CPU at 3 epochs, with equal accuracy.

The full pipeline report is
[comparison.md](../../../../../experiments/pam/reranker-vertex-ai/evidence/vertex/3861054446666514432/comparison.md).

## W&B screenshots

Charts tab of the W&B workspace, project `reranker-vertex-ai`. Each run shows
training loss, learning rate, gradient norm, global step and epoch.

**`gpu-6ep`:** loss falls from about 1.5 to about 0.05 over about 2,680 steps. The
learning rate warms up to 2e-5, then decays linearly to zero.

![W&B charts for run gpu-6ep](wandb-gpu-6ep-charts.png)

**`gpu-3ep`:** the same schedule over about 1,340 steps.

![W&B charts for run gpu-3ep](wandb-gpu-3ep-charts.png)

**`gpu-3ep-repeat`:** an exact repeat of `gpu-3ep` as a noise check. Its curves
match the original.

![W&B charts for run gpu-3ep-repeat](wandb-gpu-3ep-repeat-charts.png)

## Limits

- The metrics come from reused development rows and frozen MiniLM candidates,
  not a held-out test set, so they do not justify a production change.
- Repeat runs give identical rankings but not byte-identical weights.
- The cloud RAG service still runs with `RERANKER_MODE=off`; this experiment does
  not change the deployed system.
