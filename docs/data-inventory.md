# Current data and model inventory

**November 12 current-use note:** the
[November 11 cloud record](milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md#vertex-ai-pipeline-run)
documents a separate Vertex ERE snapshot → select → validate run, its GCS
history/selection outputs and a promoted service bundle-load event. That is not
publication or independent restore of the original November 6 local pilot or
the prepared DVC candidates below. The cloud run has its own snapshot/run hashes;
its BIC differs slightly from the reviewed local run. Cloud RAG had
`RERANKER_MODE=off`, so the local selected-model evidence does not establish
cloud MiniLM inference. No new cloud or recovery checks were run for this note.

**November 6 addition:** the [ERE stage 1 record](milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
adds seven frozen numerical histories (309 months each, 211,992 raw bytes) under
`artifacts/ere/martin-pilot-2026-11-06/history/`, plus an offline fitted selection
report. Compact manifests/report/parity evidence are registered in the source-data
manifest; the ignored raw histories and complete run have no verified remote
recovery yet. The optional ERE service now consumes the verified selection bundle
at runtime; Chroma and factual observation acquisition remain separate. See
[application integration](milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
and [Martin's review handoff](milestones/ms3/ERE_MARTIN_REVIEW.md). The November 4
inspection and its counts below remain historical.

**Inspection record · November 4, 2026.** The baseline is main commit
[`e481b140301ef18c9efd83ccd2e530657486627e`](https://github.com/harelgabainew/AC215_3_Continents/tree/e481b140301ef18c9efd83ccd2e530657486627e),
before the current versioning changes. The [companion inventory](../data/inventory-2026-11-04.json)
records 83 assets and 651 scoped files, including local sizes, tracking state,
provenance and selected hashes. It describes the inspected checkout, including
ignored local artifacts; it is not a list of files available from a fresh clone.
Local presence does not establish remote recovery. No credentials or `.env`
contents were inspected.

The [source-data registry](../data/manifest.json) and
[integrity checker](../scripts/check_data_integrity.py) covered 80 Git
input, fixture, scientific-evidence and DVC-pointer files at that inspection;
the November 6 registry validates 170 files after subsequent evidence additions. The broader inspection
inventory records ignored bulk files as well. Each registry fingerprint states
whether it covers exact bytes or LF-normalized text; the checker validates those
versions without downloading data or changing labels. Its result does not verify
bulk model availability, DVC remote objects or cloud recovery.

## Active runtime inputs

| Path | Verified contents and purpose | Version/provenance |
| --- | --- | --- |
| `configs/fred_catalog.json` | 1,000 FRED series **metadata records**, not numerical histories | `fred-popular-1000-2026-10-15`; acquired `2026-10-15T16:50:12.128781+00:00`; exact raw SHA256 `413ed9a86f179cefee195495f59e18a2bb97d366f831a15d04bcbc2e4cddf62d` |
| `configs/catalog.yaml` | Reviewed aliases, units and catalog compatibility | Policy `fred-calculations-5`; Git versioned |
| `configs/metric_phrases.json` | 78 reviewed grounding phrase mappings | Git versioned; raw worktree and Git hashes differ only by line endings |
| `configs/chunking_policy.yaml` | Metadata chunks: 120 words, one-sentence overlap | Document version `sentence-notes120-overlap1-v3` (v3 keeps a sentence's final period when a link is removed); runtime computes fingerprint from parsed policy JSON |
| `configs/verifier_policy.yaml` | Deterministic historical calculation semantics | `fred-calculations-5`; not a learned model |
| `artifacts/series-reranker-v1/` | Selected cross-encoder, tokenizer and configuration; **8 files, 91,581,803 bytes** | `cross-encoder-16cd8f0835fdc919`; all **7 declared member hashes verified**; local ignored bundle, release backed, no baseline DVC pointer |

The catalog contains 502 monthly, 190 quarterly, 159 daily, 83 annual, 64 weekly and 2 `NA` frequency records. Numeric data is fetched separately. Catalog coverage does not establish sufficient histories, common dates, comparable units or forecast eligibility.

The selected model weights SHA256 is `16cd8f0835fdc919b524a122e1f21f6a5a22aac4a68bcd8870e50b5defa31bd8`; manifest SHA256 is `a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1`. Its original training used 1,430 queries / 7,150 pairs, three epochs and seed 42. The manifest records historical ranking policy `preserve-rule-matches-v1`; current runtime uses `preserve-rules-dollar-basis-v2`. This policy difference is deliberate provenance, not evidence of modified weights. Runtime loads no experiment module.

The two local release ZIP copies under `artifacts/ms2-h1/` are each 83,438,597 bytes with SHA256 `265e05877267eea6f07ee1fd93eaa35aeb14eeca4bdf91f4d9bfbaa277577b3d`. The GitHub release is `series-reranker-v1` in `harelgabainew/AC215_3_Continents`. Local archives are verified; this inventory did not re-download the release.

## Git-versioned development and test data

| Path | Count | Boundary |
| --- | ---: | --- |
| `ml/data/examples/fred_popular_1000.jsonl` | 3,000 | Three synthetic metadata-derived templates per catalog series. Every row has `observations_fetched=false`; these are not independently observed numerical truths. |
| `ml/data/evaluation/grounding_development.json` | 30 | Developer-authored grounding regression; 20 expected specifications and 10 null outcomes. Not an untouched benchmark. |
| `golden_dataset/golden_claims.jsonl` | 174 | Team-authored, repeatedly used historical regression claims. Verdicts: 75 SUPPORTED, 70 REFUTED, 18 NO_CONCLUSION, 11 OUT_OF_SCOPE. |
| `golden_dataset/checks.jsonl` | 174 | Matching expected specifications; evaluation-only answers, never production inference inputs. |
| `golden_dataset/evidence/grounding-observations-2026-10-18.json` | 269 observations | Real recorded FRED points used by offline transport replay. Not a fresh provider evaluation or runtime fallback. |
| `tests/fixtures/reranker_parity.json` | 3 cases | Fixed parity checks tied to selected model weights. Not training or an accuracy benchmark. |
| `experiments/harel/semantic-grounding-2026-10/data/development.jsonl` | 2,838 | Frozen train 1,800 / validation 494 / test 544; metadata-derived queries, 200 represented series, 94 housing IDs held out from training and negatives. |
| `experiments/harel/semantic-grounding-2026-10/data/challenge.jsonl` | 112 | Separately agent-authored frozen challenge cases; not human or naturally sampled evidence. |
| `experiments/harel/semantic-grounding-2026-10/data/golden.jsonl` | 174 | Derivative of the same team golden claims; do not count as another independent 174 examples. |
| `experiments/harel/semantic-grounding-2026-10/data/official_releases.jsonl` | 24 | Four BLS/BEA releases, with agent annotations; 22 answerable, 1 ambiguous, 1 out-of-coverage. `spec=null`; not ordinary direction-extraction labels. |

The frozen semantic manifest matches the dataset raw SHA256 `047cda8240d82e834ae6fb8ad12dd52391eec3dfe24ff7d28a4a9f2bfbb3e7b7`. Historical audit limitations remain: 30 development examples request dates outside pinned coverage, and 178 of 203 test series/date pairs overlap training. The split tests wording/family changes; it does not establish independent temporal generalization. Keep these data and caveats frozen. The release-vintage check on 12/12 annotated numbers does not establish accuracy on all 24 extraction cases.

`golden_dataset/verify_claims.py` rewrites labels. Use `scripts/evaluate_golden.py` to evaluate the frozen labels; do not regenerate answers during an integrity audit. Keep dated runs distinct: tracked October 18 integrated live evidence measured 163/174, while a later ignored October 20 run measured 159/174 with four HTTP 503 failures.

## Added during the November 4 argument integration

The pre-integration inventory above and its machine-readable snapshot remain
historical measurements. Current small-data identity is checked by
[`data/manifest.json`](../data/manifest.json), which now also inventories:

- `golden_dataset/arguments/`: agent-authored argument development/edge cases and
  source-span/link labels, with their own [provenance](../golden_dataset/arguments/README.md).
- Dated `experiments/harel/jev-grounding*`, `argument-decomposition*` and
  `argument-fred-handoff*`: selected prompts, captured model outputs, evaluation
  reports and downstream handoff evidence. Keep their original limitations.
- `tests/fixtures/jev/`: compressed actual model/FRED recordings, replay response
  envelopes and independent live-calculation evidence. See the [fixture guide](../tests/fixtures/jev/README.md).
- `docs/milestones/ms3/evidence/`: actual production-pipeline/browser receipts and
  validation records, separate from experimental scores.

Compressed `.gz` recordings and `.zip` evidence archives are hashed as raw bytes.
These additions do not alter the existing catalog, model weights, old golden
labels, DVC pointer or historical provider snapshots. They are regression and
selected-live evidence, not a prepared ERE training corpus or an independently
reviewed extraction acceptance set. They require no new DVC bulk publication.

## Saved local numerical histories and experimental outputs

| Path | Files / size | Provenance and status |
| --- | --- | --- |
| `experiments/harel/semantic-grounding-2026-10/cache/fred/` | 128 JSON files; 13,598,019 bytes; **324,464 observation points** | Ignored snapshots acquired October 17, 2026 between 17:04:26 and 17:23:11 UTC. Each response records series and vintage bounds. No verified remote copy. |
| `experiments/harel/semantic-grounding-2026-10/cache/metadata/` | 32 JSON files; 42,172 bytes | Ignored supplemental series metadata. Provider `last_updated` and realtime fields exist; no explicit acquisition timestamp. |
| `experiments/harel/golden-grounding-2026-10-18/cache/` | 80 JSON files; 10,720,502 bytes; **256,124 observation points** | Ignored snapshots acquired October 18, 2026, 16:33:24–16:36:45 UTC; realtime bounds October 18. Includes experimental series beyond current production eligibility. No verified remote copy. |
| `golden_dataset/results/` | 2 tracked reports; 1,231,129 bytes | Dated integration evidence. |
| `experiments/harel/semantic-grounding-2026-10/results/` | 11 tracked files; 893,465 bytes | Compact experiment metrics, plots, audits and training provenance. |
| `experiments/harel/golden-grounding-2026-10-18/results/` | 8 tracked reports; 2,127,221 bytes | Historical live, replay and interpretation evidence. |
| `experiments/harel/semantic-grounding-2026-10/runs/` | [Companion inventory](../data/inventory-2026-11-04.json) | Ignored original training/evaluation output, neural/classical checkpoints and manifests. Original retrieval run declares 1,430 training queries and pretrained revision hashes. |
| `artifacts/training-runs/` | 34 files; 274,793,115 bytes | Two completed **smoke** runs with 4 queries / 20 pairs and one exported smoke model `cross-encoder-e14b9069d9277be1`. These do not establish release-quality training. |
| `artifacts/ms2-h1/` | 39 files; 350,110,264 bytes | Packaging, duplicate archives, restored bundles and release evidence. Deduplicate publication targets. |
| `artifacts/series-selector-v1/`, `artifacts/series-selector-docker/`, `artifacts/verdict-v1/`, `artifacts/grounding-time/` | [Companion inventory](../data/inventory-2026-11-04.json) | Retired experiments/models, not current service inputs. |
| `artifacts/frontend-robustness/` | 6 files; 1,655,625,526 bytes | Browser/security/build diagnostics, including **1,628,446,873 bytes of Trivy cache** and an image tar. Not a scientific dataset. |

These are distinct cached responses and experiment artifacts, not a clean prepared all-catalog training corpus. Counts of observation points across caches can overlap; do not sum them as independent samples. Runtime provider data may revise, so preserve required snapshot bytes and acquisition/vintage metadata for reproducibility rather than silently re-fetching them under an old identity.

## Index and DVC state

Baseline committed `.dvc/config` declares remote `gcs` at `gs://dvc-the-antagonist/dvc` but no default remote. The only DVC pointer is `data/index-backup.dvc`: directory MD5 `42008093737bbe982d1e755c7c496cc6.dir`, 7 files, 12,425,405 bytes. Neither local `data/index-backup/` nor `.dvc/cache/` exists at inspection.

GCS integrity is **unverified**. The DVC 3.67.1 remote inspection encountered HTTP 401 because Application Default Credentials were unavailable, then misleadingly printed that cache and remote were in sync with exit code zero. That output does not establish successful verification. Harel subsequently directed local tool installation only and assigned cloud completion to **Pam**. Authentication, GCS publication and independent GCS recovery are deferred to [Pam's data-versioning handoff](team/PAM.md#data-versioning-handoff). Installing a CLI does not authenticate it or publish data.

The active app's separate Docker volume `the-antagonist_chroma` exists while services are stopped. A read-only copy verified that the source volume remained unchanged. Inspection found SQLite `quick_check=ok`, **15 database files totaling 19,832,818 bytes**, three collections and 2,289 total embeddings:

- `fred_series_413ed9a86f179cef_499a4c397c9ae5b4`: **1,288 embeddings covering 1,000 distinct series**; the current policy-derived collection.
- `fred_series_413ed9a86f179cef`: 1,000 embeddings; an older collection.
- `fred_series_embeddinggemma2`: one embedding; an older collection.

At that pre-integration inspection the original volume remained stopped and unchanged.
Later runtime startup may use that volume; this inventory is not a live container-status report. Its current contents differ from the old seven-file DVC snapshot; the existing `data/index-backup.dvc` still identifies that historical snapshot. A separate legacy volume, `the-antagonist-pre-pr45-1792511200648`, has a Docker-reported size of 19.83 MB. Encoder caches `the-antagonist_hf-cache` (1.521 GB) and `antagonist-training-hf-cache` (183.5 MB) are redistributable model caches, not curated project data. The legacy and encoder-cache sizes are Docker display values, not byte-accurate archive inventories.

The isolated **local DVC preflight passed** with DVC 3.67.1: add the selected
artifacts, push to an isolated local filesystem remote, then pull into a fresh
repository with an initially empty cache. The pull fetched 268 DVC objects and
restored 265 files. Every restored file's SHA256 matched its prepared source
snapshot, model or historical-input copy; the original volume remained unchanged.

| Prepared candidate | Directory MD5 | Files | Bytes |
| --- | --- | ---: | ---: |
| Current index plus snapshot manifest | `0b6b680a68b78370d344d7d632919b48.dir` | 16 | 19,836,556 |
| Selected runtime reranker | `72f56dafd39cf400f1a9b227118aa6d6.dir` | 8 | 91,581,803 |
| Historical FRED response caches plus manifest | `1cc8f42935565005d9e91f35890abbb6.dir` | 241 | 24,400,144 |

The index candidate contains the 15 database files and a snapshot manifest; it
therefore has one more file than the original database volume. The historical
bundle preserves the 240 existing numerical/metadata cache files and a manifest.
These candidate identities record successful byte recovery through a **local
filesystem remote**. They are preserved with their local DVC cache and remote in
ignored `artifacts/data-versioning-local/`; this workspace is local to the inspected
machine and is not supplied by cloning the repository. GCS authentication,
upload and recovery are deferred to Pam, and no new main-branch DVC pointer has
been published.

The restored index and selected model also passed an isolated Chroma/RAG HTTP
check: readiness reported **1,000 series and 1,288 chunks**, and the reranker was
active and available as `cross-encoder-16cd8f0835fdc919`. Exact `UNRATE` retrieval
returned `UNRATE#0`; a semantic-only request returned five distinct series with
finite distances. This checks restored service operation, not a retrieval accuracy
benchmark. A separate restored-checkpoint parity test passed **one test containing
three cases** against the committed fixture.

The HTTP check used an internal Docker network without host ports, provider
credentials, ingestion or external network access. It reused a warm encoder cache;
it did not test downloading the encoder in a clean environment. The original
volume's hashes stayed unchanged. Temporary Docker resources and the disposable
restored checkout were removed after validation; the prepared local workspace
remains for the cloud handoff.

`data/raw/`, `data/processed/`, `data/manifests/` and `data/chroma/` are empty local directories at baseline; `services/rag_api/chroma/` is absent. These facts do not imply the Docker index is missing.

## What belongs in Git, DVC or a disposable cache

Keep small curated inputs, frozen labels, split/provenance manifests, compact
scientific evidence and DVC pointers in Git. The registry and its checker protect
these files from unnoticed changes; run `python scripts/check_data_integrity.py`
from the repository root. Refresh the registry only after reviewing an intentional
change, never to hide changed answers or improve a historical result.

Use DVC for explicitly selected bulk artifacts whose exact contents matter:
current index snapshots, the canonical runtime model and numerical response
snapshots needed to replay the historical experiments. Preserve the original
acquisition/vintage metadata, dataset manifests, split limitations, training
provenance and dated results alongside them. A new index version should not be
presented as a verification of the old pointer. A historical numerical cache
should not be relabeled as prepared MS3 training data.

Pretrained download caches, vulnerability databases, build-image archives and
duplicate restore copies belong outside the curated dataset. Historical trained
models and predictions can be archived when needed to reproduce a specific
experiment, with their original manifests; they should not be advertised as the
selected runtime model. Never discard the only copy of experiment evidence merely
because the directory is ignored.

## Integrity and remaining boundaries

Nine of twelve sampled Git input/config files have CRLF working-copy bytes and LF committed bytes. Every one of those comparisons is identical after line-ending normalization. This is **not a semantic data change**. The catalog and frozen semantic dataset preserve exact bytes through existing `.gitattributes`; generated example data is explicitly LF. New cross-platform manifests should state whether each fingerprint covers exact bytes, Git-normalized text or parsed semantic content. Preserve raw identities already embedded in historical reports. A portable Git dataset checker should not accidentally reject a Linux checkout because it hardcodes a Windows raw SHA256.

The planned `ml/data/evaluation/arguments_development.jsonl`, `arguments_holdout.jsonl` and `arguments_manifest.json` paths remain absent; actual argument development/recording paths are listed above. `artifacts/ere/martin-pilot-2026-11-06/` now contains seven frozen histories and a fitted selection bundle (see the November 6 addition). This is local in-sample pilot evidence, not an all-catalog numerical corpus, held-out forecast evaluation or cloud training result.

Remaining versioning work:

1. Validate the source-data registry with the integrity checker; preserve the documented counts, provenance and split boundaries without rewriting frozen datasets.
2. **Pam, during the deferred cloud work:** verify authenticated GCS access, publish the locally verified candidates and repeat recovery into an empty cache from GCS. Follow the [data-versioning handoff](team/PAM.md#data-versioning-handoff). Keep the snapshot manifest, active collection, counts, catalog/policy fingerprints and file checksums with the new version. Publish replacement pointers only after remote verification; preserve the historical pointer identity in Git history.
3. Retain member validation and the existing release checksum recovery path when publishing the **canonical selected reranker bundle**. Do not publish duplicate restores, smoke models or diagnostic caches as the active model.
4. Preserve the prepared historical response-cache bundle with its provenance manifest. Label it as historical provider snapshots, not a universal MS3 training corpus; keep the original experiment labels, manifests and measurements unchanged.
5. Extend the existing argument development data and ERE pilot/cloud bundles only
   through their design/evaluation gates. Chronological held-out numerical splits
   and forecasting artifacts remain unfinished; keep development and untouched
   evaluation roles explicit.

Do not run `dvc add artifacts` wholesale: it mixes the selected model, multiple duplicates, retired models, smoke runs, logs, build images and large vulnerability databases.
