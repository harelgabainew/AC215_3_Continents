# H1: selected MiniLM model handoff

> **Current use of this historical handoff.** The checksum-pinned model restore remains useful. Use the [maintained RAG guide](../../../../../services/rag_api/README.md#candidate-reranker) and [startup runbook](../../../../../infra/runbooks/startup.md) for today's service setup. The later [locked reranker-only CPU training workflow](../../../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md) now exists; the original training-scope discussion below describes October 18 before that work. Download links use the current repository name. [Original handoff at the documentation baseline](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md) preserves the earlier navigation and commands. Checksums, validation results and acceptance claims below are unchanged.

Prepared October 18, 2026. Owner: Harel. **Harel's packaging and local validation are complete. Martin subsequently verified release access, hashes, loading and active ranking on his machine.** See [Martin's recorded handoff](../martin-2026-10-18/README.md). His run used an existing checkout with unrelated local frontend changes, so clean-checkout acceptance remains open.

Use the private [series-reranker-v1 release](https://github.com/harelgabainew/AC215_3_Continents/releases/tag/series-reranker-v1). It contains `series-reranker-v1.zip`, `SHA256SUMS.txt`, the original handoff guide and `h1-validation.json`. GitHub authentication and access to the existing repository are required. The release attachments and validation JSON retain their original pre-acceptance status; Martin's later evidence is recorded separately above.

The release targets code commit `9fa87067b6317848fca3441c6eb342a687160c7f`, the agreed sprint base. The selected weights and runtime code are unchanged. H1 adds packaging, evidence and documentation; it does not retrain models, change contracts or complete H2-H4/M1.

## 1. What Martin receives

| Item | Value |
|---|---|
| Model | `cross-encoder-16cd8f0835fdc919` |
| ZIP size | 83,438,597 bytes (about 79.6 MiB) |
| ZIP SHA-256 | `265e05877267eea6f07ee1fd93eaa35aeb14eeca4bdf91f4d9bfbaa277577b3d` |
| Manifest SHA-256 | `a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1` |
| Weights SHA-256 | `16cd8f0835fdc919b524a122e1f21f6a5a22aac4a68bcd8870e50b5defa31bd8` |
| Runtime policy | `preserve-rules-dollar-basis-v2` |
| Manifest's original evaluation policy | `preserve-rule-matches-v1` (intentionally preserved) |

Extracting into `artifacts/` produces:

```text
artifacts/
  series-reranker-v1/
    manifest.json
    model.safetensors
    config.json
    config_sentence_transformers.json
    modules.json
    sentence_bert_config.json
    tokenizer.json
    tokenizer_config.json
  series-reranker-v1-LICENSE.txt
  series-reranker-v1-NOTICE.txt
  series-reranker-v1-UPSTREAM.md
```

All eight model files are required. The manifest hashes the other seven; the guide pins the manifest itself. Attribution stays beside the model directory because the validator rejects extra files inside it. The upstream model card declares Apache-2.0; the archive includes that license, a modification notice and the pinned upstream card.

The bundle contains inference weights/tokenizer/configuration, not Chroma, the frozen EmbeddingGemma encoder, credentials, an environment, or all historical experiment checkpoints. M1 still needs the normal Compose image builds, ingestion and encoder download/cache. The model path is repository-relative on the host and `/app/artifacts/series-reranker-v1` inside RAG.

## 2. Download and restore (PowerShell)

Run from Martin's own `the-antagonist/` checkout, on his existing M1 branch. It must include the agreed base above. No branch switch or merge of Harel's documentation is needed to use the artifact. First ensure `gh` is authenticated to an account with repository access.

This refuses to replace an existing model. If the destination already exists, validate it before deciding on any replacement.

```powershell
$ErrorActionPreference = 'Stop'
$downloadDir = 'artifacts/ms2-h1-download'
$artifactRoot = 'artifacts'
$modelDir = Join-Path $artifactRoot 'series-reranker-v1'
if (Test-Path -LiteralPath $modelDir) {
    throw "Model directory already exists: $modelDir. Do not overwrite it."
}
New-Item -ItemType Directory -Force -Path $downloadDir | Out-Null
gh release download series-reranker-v1 --repo harelgabainew/AC215_3_Continents --pattern 'series-reranker-v1.zip' --pattern 'SHA256SUMS.txt' --dir $downloadDir
if ($LASTEXITCODE -ne 0) { throw 'GitHub download failed; check authentication and access.' }

$zip = Join-Path $downloadDir 'series-reranker-v1.zip'
$expectedZip = '265e05877267eea6f07ee1fd93eaa35aeb14eeca4bdf91f4d9bfbaa277577b3d'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedZip) {
    throw 'ZIP checksum mismatch. Do not extract.'
}
Expand-Archive -LiteralPath $zip -DestinationPath $artifactRoot
$manifestPath = Join-Path $modelDir 'manifest.json'
$expectedManifest = 'a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1'
if ((Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedManifest) {
    throw 'Manifest checksum mismatch.'
}
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
foreach ($entry in $manifest.files.PSObject.Properties) {
    $file = Join-Path $modelDir $entry.Name
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value) {
        throw "Model file checksum mismatch: $($entry.Name)"
    }
}
"Verified $($manifest.model_version)"
```

The runtime separately checks the exact file inventory, catalog fingerprint, document policy, embedding revision and inference settings before loading. Do not repair compatibility errors by changing the manifest or its hashes. Repository ignores keep these large artifacts out of Git.

## 3. Load into Martin's M1 stack and prove it ran

Check the root `.env` for old overrides. These are already the current Compose defaults:

```dotenv
RERANKER_MODE=active
RERANKER_MODEL_PATH=/app/artifacts/series-reranker-v1
```

For an already built, ingested stack, recreate only RAG so its startup loader reads the restored files:

```powershell
docker compose up -d --no-deps --force-recreate rag_api
if ($LASTEXITCODE -ne 0) { throw 'RAG recreation failed.' }
```

For a first startup, follow the normal repository setup/M1 instructions. Wait for readiness; a cold encoder load can take time. The following uses the default host port; adjust only if Martin deliberately changed it.

```powershell
$ready = Invoke-RestMethod 'http://127.0.0.1:8001/ready'
$ready | ConvertTo-Json -Depth 6
if (-not $ready.ready -or -not $ready.reranker.available -or $ready.reranker.mode -ne 'active' -or $ready.reranker.model_version -ne 'cross-encoder-16cd8f0835fdc919' -or $ready.reranker.policy_version -ne 'preserve-rules-dollar-basis-v2') {
    throw 'The expected active reranker is not ready.'
}
$body = @{
    query = 'Without seasonal adjustment, total U.S. nonfarm payroll employment was lower in February 2024 than in January 2024.'
    top_k = 5
} | ConvertTo-Json
$hits = Invoke-RestMethod 'http://127.0.0.1:8001/search' -Method Post -ContentType 'application/json' -Body $body
$hits | Select-Object id, match_type, reranking | ConvertTo-Json -Depth 6
if ($hits.Count -ne 5 -or @($hits | Where-Object {
    $_.reranking.status -ne 'applied' -or $_.reranking.model_version -ne 'cross-encoder-16cd8f0835fdc919' -or $_.reranking.policy_version -ne 'preserve-rules-dollar-basis-v2'
}).Count -ne 0) {
    throw 'Expected five candidates with the selected reranker applied.'
}
if ($hits[0].id -ne 'PAYNSA') { throw 'Unexpected first series; retain the response for investigation.' }
```

Harel's observed original order was `PAYEMS, PAYNSA, ADPMNUSNERSA, ADPWNUSNERSA, USPRIV`; the reranker promoted `PAYNSA` to first. This is a reused ranking example, not a new accuracy benchmark or a verified numerical verdict.

Do not use an exact-ID-only query as the sole loading test: a single candidate can legitimately skip reranking. Do not set `semantic_only: true`, which intentionally bypasses it. Ordinary retrieval can be ready when the model is unavailable; `ready: true` alone is insufficient.

## 4. What Harel actually verified

- Original manifest and all seven file hashes; ZIP member allowlist, CRC and byte-identical clean extraction.
- Authenticated GitHub release download with the same ZIP SHA-256, followed by the documented PowerShell extraction/hash checks.
- Restored checkpoint loaded on CPU in the existing test image with `--network none`, read-only artifact mount and no GPU. The actual checkpoint test passed: **one pytest test covering three frozen query/candidate cases**, checking order, logits within tolerance and unchanged input records. One existing Chroma deprecation warning; no test failures.
- Live RAG readiness: active/available, correct model and policy, 1,000 series and 1,288 chunks. Multi-candidate HTTP search: five `applied` results, `PAYNSA` promoted from rank two to one.
- Live frontend proxy/API readiness: `ready: true`, `mode: live`, 1,000 series.

The offline test used `the-antagonist-rag-tests` image ID `sha256:5c53412376fbb86ce5f959c4f90b2e5661de9f92115de14b25771b6859d2c7b7`. It tested a clean extracted checkpoint in a fresh container, **not a clean machine/image build**. The HTTP check used the existing running stack and its identical original checkpoint. Neither replaces Martin's M1.

Machine-readable evidence is in [h1-validation.json](https://github.com/harelgabainew/AC215_3_Continents/releases/download/series-reranker-v1/h1-validation.json). No new quality evaluation or training run is claimed.

## 5. Training versus inference: the explanation for the TA

**Training changes weights.** In `experiments/harel/semantic-grounding-2026-10/retrieval.py`, `train_crossencoder` fine-tunes `cross-encoder/ms-marco-MiniLM-L6-v2` on query/metadata relevance pairs. The selected run used 1,430 positive queries and four distinct hard negatives per query: 7,150 pairs. The loss is binary cross-entropy with positive weight 4; three epochs, batch 16, learning rate 0.00002, warmup ratio 0.1, maximum length 256 and seed 42. CUDA enables FP16. Its source revision is `233902d25c440f23af6f7d6e94d2946bac0bee0a`; training records are under the experiment's `results/training-provenance.json`.

**Export packages existing weights.** `ml/src/antagonist_ml/training/export_reranker.py` checks a completed training run, copies seven inference files and writes a compatibility/hash manifest last. It refuses overwrite. It does not train or download a model. This handoff packages the already exported selected artifact unchanged.

**Inference scores new pairs without learning.** `services/rag_api/reranker.py` validates and loads the local checkpoint once on CPU. It scores up to five candidate documents; `ranking_policy.py` applies the rule-preserving ordering. Exact-ID/alias handling and deterministic grounding/calculation remain authoritative. A relevance score is not a truth probability, and a missing candidate cannot be recovered by reordering.

The original research environment was Python 3.13, PyTorch 2.13.0+cu130, Sentence Transformers 6.1.0 and Transformers 5.19.0 on an RTX 4070 Laptop GPU. Its full freeze and portable, user-selected environment path are documented in the [experiment README](../../../../../experiments/harel/semantic-grounding-2026-10/README.md#files-and-reproduction). Runtime instead uses the RAG container's locked environment; Martin does not install that CUDA research environment for M1.

The research script trains/evaluates A and experimental B plus comparison systems; it is not a dedicated A-only training command. A fresh run resolves and records upstream revisions; resuming uses the saved revisions/configuration. New training needs a new output/export directory and artifact identity. Exact GPU-weight reproduction across machines is not promised. Containerized training, if required by the revised rubric, is still a separate scope decision: the existing ML Dockerfile packages the exporter/tests, not training.

## 6. Martin's return handoff

The download/load evidence has now been received and reviewed alongside Harel's artifact identities. The checklist below remains the original request for reproducibility; clean-checkout and broader milestone acceptance are separate open work.

Please send Harel the following sanitized evidence under `docs/milestones/ms2/evidence/martin-2026-10-18/`:

1. Confirm you could download with your own GitHub account and that ZIP/file hashes passed.
2. Record your checkout commit, OS/architecture, Docker/Compose versions and startup result.
3. Capture RAG readiness and the five-candidate response above, showing `applied`, model and policy versions.
4. Report any access/build/load failure instead of marking acceptance complete. Do not include `.env`, keys or tokens.

No retraining is needed. Continue M1/M3 runtime work on your own branch. Harel has not changed Compose, Dockerfiles, locks, RAG runtime source, contracts, the selected checkpoint or the accepted completion plan. Martin may link this guide from his RAG/runbook updates so fresh-checkout instructions no longer imply retraining is required.
