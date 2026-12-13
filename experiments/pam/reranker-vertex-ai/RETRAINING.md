# Reranker retraining and promotion

[MS5 evidence](../../../docs/milestones/ms5/README.md) · [Release and recovery](../../../infra/runbooks/ms5-release-automation.md) · [Compiled pipeline](vertexpipeline/reranker_pipeline.yaml)

The reranker orders economic series for a claim. A training job can finish without replacing the serving model. Vertex AI runs the training pipeline. RAG loads the approved files from Cloud Storage and serves predictions on GKE. Vertex Model Registry holds references to approved exports. There is no additional prediction endpoint.

## What starts a run

- A [push to main](../../../.github/workflows/deploy-reranker.yml) affecting training data, retrieval, model code, dependencies, catalog or preprocessing starts a workflow. The workflow lists the exact paths and exclusions. It requires successful CI on current main before paid training.
- The [monthly scheduler](README.md#monthly-schedule) checks the deployed inputs at 06:00 UTC on the first day of the month. Operators can also dispatch the workflow manually. A [guard](vertexpipeline/reranker_pipeline_steps/guard.py) rejects overlapping jobs.
- If a newer commit supersedes a release before submission, inspect the two commits. When a change to training inputs still needs a run, dispatch the training workflow on tested current main. The monthly scheduler can only inspect inputs already baked into its images.

## Before training

[Check-data](vertexpipeline/reranker_pipeline_steps/check_data.py) runs once before six CPU/GPU tasks. It uses the same [row preparation](train_reranker.py) as the trainer. It checks the frozen data checksum, unique IDs, catalog targets, held-out series and normalized text overlap across splits. Only answerable single-target rows are eligible.

| Measure | Rule | December 13 local check |
| --- | --- | --- |
| Total and eligible rows | Both splits must be nonempty | 2,838 total, 1,430 training, 762 evaluation |
| Excluded rows | At most 30% of input | 22.76% |
| Empty or duplicate training texts | Zero after whitespace and case normalization | 0 |
| Largest share of one target series | At most 3% of eligible training rows | 1.26% |
| Share per economic family | All seven reviewed families present, each 8–25% | 11.75–17.62% |

These limits detect changes in dataset composition. Excluded rows include intentionally unsupported cases. Their share cannot estimate labeling error. Review the policy when adding a new family. Commit the dataset, its matching manifest and the [data inventory](../../../data/README.md) together. CI verifies the training split count and selected row IDs. The 1,430-row assertion applies to the original dataset checksum only.

**When to skip.** The first run without a validated input record trains. Later full jobs compare the recipe, evaluation set, data digest and training row hashes against the last validated inputs for the confirmed release. Identical inputs skip all six trainers. Pure additions below 5% of the previous training count accumulate until the threshold is met. Changes to existing rows, removals, evaluation changes or a new recipe proceed immediately. This preserves small corrections while avoiding repeated training on tiny additions. The decision and hashes are in `check-data/inputs.json` under the job directory. A skipped job never changes the model pointer.

## During training

The [six configurations](vertexpipeline/reranker_pipeline_steps/runs.py) use a fixed seed. A requested GPU must be available. Each trainer checks for changed parameters and records the loss history. Full runs require finite, nonnegative aggregate and logged losses, at least two logged intervals and a final interval below the first. Fluctuations between the two are allowed. The four-query smoke run may finish before any intervals are logged. It still requires a valid aggregate and cannot publish.

## After training

1. [Compare](vertexpipeline/reranker_pipeline_steps/compare.py) collects all six runs. The [gate](vertexpipeline/reranker_pipeline_steps/gate.py) requires **every** full run to gain at least **0.02 MRR@5** over its own initial model and reach **0.90 top-1 accuracy**. A stricter `minMrrGain` can be set in Pulumi. Missing, invalid or incomplete evaluation results block promotion.
2. MRR@5 averages the reciprocal rank of the correct series, scoring zero outside the first five. Top-1 accuracy measures how often the first result is correct. Requiring both limits marginal improvements that still leave the wrong series first. The highest final MRR@5 wins, with ties resolved in the [declared order](vertexpipeline/reranker_pipeline_steps/runs.py).
3. If there is a confirmed release, verify its manifest and replay it alongside the winner on the **same current queries and CPU-generated MiniLM candidates**. Neither metric may decrease. A changed production pointer stops publication. The thresholds were chosen after reviewing development results. These queries do not establish accuracy on unseen claims or on the live retrieval index.
4. [Publish](vertexpipeline/reranker_pipeline_steps/publish.py) verifies the selected weights and export. It [registers a reference version](vertexpipeline/reranker_pipeline_steps/registry.py) under `antagonist-reranker`, keyed by manifest digest. The version description points to the GCS manifest. Registration failure stops the pointer update. The registry entry records approval, not live traffic. Check `published/<job>.json` for rollout status.
5. An identical confirmed manifest keeps the current pointer and revision. A changed manifest goes through Cloud Run readiness and publication confirmation. Only confirmed or identical approved results update the input record at `validated/<manifest SHA-256>.json` in the releases bucket. The [GKE sync workflow](../../../.github/workflows/sync-gke-reranker.yml) runs on successful workflow completion plus an hourly fallback at minute 7 UTC. Unchanged models require no GKE restart.

## How to verify

Run `just test-training`, `just test-training-pipeline` and `just test-infra` from the root. To check that the pipeline definition and compiled graph agree, run

```sh
uv run --project services/ere/vertexpipeline --locked python experiments/pam/reranker-vertex-ai/vertexpipeline/pipeline.py --check
```

Inspect `comparison/comparison.json`, `gate/gate.json` and `gate/registry.json` under the job directory. A rejected job can stop before later receipts exist. Use [rollback instructions](README.md#release-gate-and-rag-releases) for a failed rollout.

### Evidence boundaries

- **December 12 cloud run.** [All six configurations completed](../../../docs/milestones/ms5/evidence/release-2026-12-12/README.md#completed-code-triggered-training-and-publication). The policy then required a positive gain. The model was identical and GKE confirmed it was already loaded. The stronger gate and registry integration were added later.
- **December 13 local replay.** The confirmed export `cross-encoder-c870529a20a52977` scored 0.9160105 on both metrics across 762 development queries. An older checkpoint `cross-encoder-16cd8f0835fdc919` scored 0.9131671 MRR@5 and 0.9107612 top-1. The comparison rejects that regression. This was a CPU replay without network access in the test container. Registry API calls and rollback paths were tested with mocks.
