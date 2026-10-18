# Reranker-only CPU training

This is the containerized training entry point for model A. It reuses the
original experiment's corpus, hard-negative mining, loss and three-epoch
cross-encoder trainer. The MiniLM encoder is frozen and only supplies candidates
and hard negatives; model B is not fine-tuned. API, RAG, FRED credentials and a
GPU are not required. The historical A/B/C/D experiment and its CUDA freeze
remain unchanged.

## Environment and scope

- Python 3.13; uv 0.12.16; committed `pyproject.toml` and `uv.lock`.
- CPU PyTorch 2.13.0, Sentence Transformers 6.1.0, Transformers 5.19.0.
- Both upstream MiniLM revisions are pinned in `train_reranker.py`.
- Same positive/four-hard-negative recipe, batch 16, maximum length 256,
  BCE positive weight 4, three epochs, learning rate 0.00002, warmup 0.1,
  seed 42. The full frozen dataset supplies 1,430 training queries/7,150 pairs.
- Evaluation uses the non-training, unambiguous rows in `development.jsonl`.
  Frozen MiniLM supplies its top five candidates. This is not the production
  EmbeddingGemma baseline or an independent natural-language quality benchmark.
- CPU execution has FP16 disabled. Different hardware and dependency environments
  need not reproduce the original CUDA weights. Every run gets its own hashes.

## Run from the repository root (PowerShell)

```powershell
$project = 'experiments/harel/semantic-grounding-2026-10'
docker build --target runtime -f "$project/Dockerfile" -t antagonist-reranker-training .
New-Item -ItemType Directory -Force -Path artifacts/training-runs | Out-Null
$outputRoot = (Resolve-Path artifacts/training-runs).Path

# Actual training on four queries (20 pairs), with four evaluation queries.
# Diagnostic only: validates weight updates and output, not model quality.
docker run --rm --mount "type=bind,source=$outputRoot,target=/outputs" --mount type=volume,source=antagonist-training-hf-cache,target=/cache/huggingface antagonist-reranker-training --output /outputs/reranker-cpu-smoke --smoke

# Full three-epoch training; choose a new output name for every run.
docker run --rm --mount "type=bind,source=$outputRoot,target=/outputs" --mount type=volume,source=antagonist-training-hf-cache,target=/cache/huggingface antagonist-reranker-training --output /outputs/reranker-cpu-full
```

Check each command's exit code before proceeding. First use downloads the two
public upstream models; internet access and sufficient CPU time/disk are needed.
Only the output directory and a separate training-model cache are mounted.
Training cannot access the live Chroma volume or the selected model directory
inside RAG. Outputs are ignored by Git.

After caching the pinned models, add `--network none` to `docker run` and
`--local-files-only` after the image name to enforce offline execution. The
training image defaults to `--help`; it never trains implicitly.

For local development instead of Docker:

```powershell
uv sync --project $project --locked
uv run --project $project --locked python "$project/train_reranker.py" --output artifacts/reranker-local-smoke --smoke
```

The CPU project lock is for this selected workflow. The old
`requirements-freeze.txt` describes the broader historical CUDA experiment;
do not install it over this environment or treat this lock as a reproduction
of every historical B/C/D/plotting command.

## Outputs, export and loading

`manifest.json` records completion status, data/catalog/document hashes, pinned
model revisions, package versions, code/lock hashes, query/pair counts, run kind,
before/after parameter hashes and final weights SHA-256. Existing run directories
are refused before loading models. Failed runs retain `status: started`; export
rejects incomplete runs. Training/evaluation text overlap, unknown catalog IDs,
held-out training positives and changed frozen dataset bytes are rejected.

Other outputs are `training_negatives.jsonl`, `evaluation.json`, per-query
evaluation predictions, and `crossencoder/{training.json,model/}`. Evaluation
results describe before/after ranking on reused metadata examples. A smoke run
must never be presented as a deployable quality result.

Export to a **new** artifact directory after inspecting the run:

```powershell
uv run --project ml --locked python -m antagonist_ml.training.export_reranker --run artifacts/training-runs/reranker-cpu-smoke --output artifacts/training-runs/reranker-cpu-smoke-export
```

The exporter accepts explicit pinned retrieval compatibility without requiring
a live RAG readiness capture. Historical exports with `current_rag_service`
remain supported. The resulting manifest records `training.run_kind` and uses
the new weights' hash for model identity. No automatic deployment, release
upload, configuration change or replacement of `artifacts/series-reranker-v1`
occurs. Production continues using the previously reviewed release.

## Validation

```powershell
docker build --target tests -f "$project/Dockerfile" -t antagonist-training-tests .
docker run --rm --network none antagonist-training-tests
uv run --project ml --locked python -m pytest -q tests/ml
```

These tests check data isolation, frozen-input integrity and refusal to replace
an existing run without downloading models. The dedicated training CI workflow
builds the environment and runs those tests with networking disabled. Real model
training/export/loading is a separate smoke check; it is not silently performed
in ordinary CI. See the [containerization validation record](../../../docs/milestones/ms2/evidence/harel-2026-10-18/training-containers.md)
for what was actually executed.

`make train-reranker TRAIN_ARGS=--smoke` is an equivalent Docker entry point,
writing to `artifacts/training-runs/reranker-training`; `make test-training` runs the container
tests. Obsolete selector/verdict training commands have been removed.
