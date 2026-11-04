# Jev v2 experiment: actual RAG runtime and retrieval evidence

Recorded on November 4, 2026, against production source at
`fceab5bce295de04a3efca221a276cfe4fdb3c6c`. Retrieval preparation built the current
RAG service and used its complete metadata index and trained reranker. The
retrieval exporter made no Jev calls, fetched no numerical FRED observations,
and changed no production
source, configuration, original index volume or model artifact.

No application containers were running when this isolated setup began. The
original Docker volumes and restored weights already existed. The two experiment
containers are the only containers this procedure starts; stop/remove them by
name when the experiment finishes.

**Final lifecycle status — November 4, 2026, 14:59 UTC:** after all evaluation
calls finished, both experiment containers were stopped and removed. The isolated
index volume, original index volume, encoder cache, model artifacts, built images
and experiment network were preserved. All seven other container IDs/states were
unchanged across teardown; the eleven recorded production-source hashes and
model/manifest hashes still matched the original retrieval snapshot. The original
runtime was not modified by this retrieval experiment.

To rerun on this machine, reuse the preserved network/index copy and execute the
two `docker.exe run` commands below. Skip network/volume creation and copying;
the copy's empty-target guard intentionally rejects an already populated volume.
`docker.exe start` cannot resume containers that have been removed.

## Assets and frozen identities

| Asset | Recorded identity |
| --- | --- |
| RAG container / built image tag | `antagonist-jev-v2-rag` / `antagonist-jev-v2-rag:latest` |
| Built RAG image digest | `sha256:490cdfd19ad44ecd9cc45a28aa1ed7e453612b5987894ca861df0dfe701ae54f` |
| Chroma container | `antagonist-jev-v2-chroma` |
| Chroma image | `chromadb/chroma:1.5.9` |
| Chroma image digest | `sha256:1e0b73a187a28757c572acba508c46f48c9e8b0acaf5c20e6d95cdedce1acdf6` |
| Isolated network | `antagonist-jev-v2` |
| Source index volume, mounted read-only for copying | `the-antagonist_chroma` |
| Isolated writable index copy | `antagonist-jev-v2-chroma` |
| Existing encoder cache, mounted read-only | `the-antagonist_hf-cache` |
| Read-only reranker mount | `artifacts/series-reranker-v1` → `/app/artifacts/series-reranker-v1` |
| Collection | `fred_series_413ed9a86f179cef_499a4c397c9ae5b4` |
| Series / chunks | `1000` / `1288` |
| Catalog fingerprint | `413ed9a86f179cefee195495f59e18a2bb97d366f831a15d04bcbc2e4cddf62d` |
| Encoder / pinned revision | `google/embeddinggemma-2` / `914f7f89142e33e77833254d9c9b90c3cef7303b` |
| Document policy | `sentence-notes120-overlap1-v2` |
| Reranker model version | `cross-encoder-16cd8f0835fdc919` |
| Reranker weights SHA-256 | `16cd8f0835fdc919b524a122e1f21f6a5a22aac4a68bcd8870e50b5defa31bd8` |
| Manifest SHA-256 | `a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1` |
| Active ranking policy | `preserve-rules-dollar-basis-v2` |

`/ready` reported `ready: true`, the counts/fingerprints above, and
`reranker.mode: active`, `available: true`, `error_type: null`. Its counters are
mutable runtime totals, not frozen artifact identities. Each retrieval export
records readiness, local source SHA-256 hashes, the weight/manifest hashes and
per-result provenance. Local source hashes do not independently attest a remote
service's image; the local image digest above records the container used here.

## Recreate the recorded setup

Run these commands in WSL Bash from the repository root with Docker Desktop
running. `docker.exe`, `python.exe` and `uv.exe` use the Windows host; its published
RAG address is `http://127.0.0.1:8001`. Port 8001 and the experiment names must be
available. The original Chroma service must be stopped while its persistent
volume is copied, as it was for this run.

The existing source index/cache and restored model are prerequisites. Verify
them before creating anything:

```bash
docker.exe ps --format '{{.Names}} {{.Ports}}'
docker.exe volume inspect the-antagonist_chroma the-antagonist_hf-cache
python.exe -c "from pathlib import Path; import json; p=Path('artifacts/series-reranker-v1'); m=json.loads((p/'manifest.json').read_bytes()); print(m['model_version'])"
```

If the model is absent on another machine, use the existing
[checksum-verified release restoration instructions](../../../docs/milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md#2-download-and-restore-powershell).
That release does not contain the index or encoder cache. A machine lacking
those assets first needs the normal [RAG setup](../../../services/rag_api/README.md);
the isolated run below does not download or regenerate them.

Build the production runtime and copy the stopped original index into a separate
volume. The copy helper is the cached Alpine image used during this run; it runs
only `sh`/`cp`, with root access to the new volume. The empty-target check prevents
merging a second snapshot into an existing copy.

```bash
docker.exe build --target runtime -f services/rag_api/Dockerfile -t antagonist-jev-v2-rag .
docker.exe network create antagonist-jev-v2
docker.exe volume create antagonist-jev-v2-chroma
docker.exe run --rm --user 0 --entrypoint sh \
  --mount type=volume,src=the-antagonist_chroma,dst=/source,readonly \
  --mount type=volume,src=antagonist-jev-v2-chroma,dst=/target \
  nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03 \
  -ec 'test -z "$(ls -A /target)" && cp -a /source/. /target/'
```

The Dockerfile uses locked Python dependencies but floating base-image tags;
a later rebuild is not guaranteed to reproduce the recorded image digest.
Reusing the recorded local image preserves that image. Always compare `/ready`
and the validated artifact fingerprints before comparing evaluation results.

Start only the isolated Chroma and RAG services. No `.env` file, API token or
credential mount is supplied. The cache and trained model are read-only, and
Hugging Face/Transformers offline mode prevents model downloads.

```bash
docker.exe run -d --name antagonist-jev-v2-chroma \
  --network antagonist-jev-v2 --network-alias chroma \
  --mount type=volume,src=antagonist-jev-v2-chroma,dst=/data \
  -e ANONYMIZED_TELEMETRY=FALSE \
  chromadb/chroma:1.5.9

jev_weights_windows=$(wslpath -w "$PWD/artifacts/series-reranker-v1")
docker.exe run -d --name antagonist-jev-v2-rag \
  --network antagonist-jev-v2 -p 127.0.0.1:8001:8001 \
  --mount type=volume,src=the-antagonist_hf-cache,dst=/root/.cache/huggingface,readonly \
  --mount "type=bind,src=$jev_weights_windows,dst=/app/artifacts/series-reranker-v1,readonly" \
  -e CHROMA_URL=http://chroma:8000 \
  -e RERANKER_MODE=active \
  -e RERANKER_MODEL_PATH=/app/artifacts/series-reranker-v1 \
  -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
  -e HF_HUB_DISABLE_TELEMETRY=1 -e ANONYMIZED_TELEMETRY=FALSE \
  -e TOKENIZERS_PARALLELISM=false \
  antagonist-jev-v2-rag

python.exe -c "import json,urllib.request; print(json.dumps(json.load(urllib.request.urlopen('http://127.0.0.1:8001/ready')),indent=2))"
```

Wait for model loading before expecting readiness. The
[exporter](retrieval.py) additionally requires the selected trained reranker to
be active/available; index readiness alone is insufficient. To resume already
created, stopped experiment containers, use `docker.exe start
antagonist-jev-v2-chroma` followed by `docker.exe start antagonist-jev-v2-rag`
instead of recreating or copying volumes.

## Export requests and preserve the retrieval boundary

The CLI consumes a JSON array containing only `id` and `text` (or strings),
never uses reference labels, refuses to overwrite existing outputs, preserves
failed cases as error records and prints aggregate progress every 50 inputs.
Use a fresh output path when rerunning. The following examples show the original
output names; those files already exist in this working copy.

```bash
python.exe experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --input experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-input-golden.json \
  --top-k 5 \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-golden-k5.json

python.exe experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --input experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-input-golden.json \
  --top-k 20 \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-golden-k20.json

uv.exe run --project services/api --locked python \
  experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --input experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-input-golden.json \
  --top-k 5 --api-augmentation \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-golden-api-k5.json
```

Raw retrieval sends `/search` with `semantic_only: false`: setting it true would
bypass the reranker. The production model scores **at most the first five initial
candidates**, even for k=20; subsequent results retain their original order and
`skipped` status. Protected exact-ID and reviewed-alias matches are identified
separately. An explicit leading series ID can return only that one indexed series.

The API-augmented arm runs the actual `SeriesRetriever` in its locked API
environment. It can append real exact-ID lookups requested by the existing
compositional parser, beyond the initial k candidates. Its exported `search_calls`
and `added_series_ids` make that behavior visible. Keep it separate from raw RAG
inputs to Jev; it is an existing-system comparator, not model-independent retrieval.
The API and Jev SDK environments have different dependency pins.

## Saved artifacts and measured limits

All paths below are relative to this directory. `runs/` is ignored local evidence,
so a fresh Git checkout alone does not contain these exports.

| Local artifact | Contents |
| --- | --- |
| `runs/retrieval-input-golden.json` | 174 original golden IDs/claim texts, without labels |
| `runs/retrieval-input-dev.json` / `runs/retrieval-input-blind.json` | 40 sanitized challenge inputs per split |
| `runs/retrieval-input-catalog.json` | 1,000 existing `:higher` templates from `ml/data/examples/fred_popular_1000.jsonl`; IDs are `catalog-` + example ID with `:` replaced by `-` |
| `runs/retrieval-input-golden-prefixed.json` | Every golden text prefixed with the same literal `Economic indicator described by this claim: ` |
| `runs/retrieval-golden-k5.json` / `runs/retrieval-golden-k20.json` / `runs/retrieval-golden-api-k5.json` | Actual raw k5, raw k20 and deployed-API k5 exports, 174 records each |
| `runs/retrieval-dev-k5.json` / `runs/retrieval-dev-k20.json` / `runs/retrieval-dev-api-k5.json` | The same three arms for 40 dev cases |
| `runs/retrieval-blind-k5.json` / `runs/retrieval-blind-k20.json` / `runs/retrieval-blind-api-k5.json` | The same three arms for 40 blind cases, initially exported without scoring; target-series coverage was inspected only after the final freeze, as recorded in `RETRIEVAL_FINDINGS.md` |
| `runs/retrieval-blind-api-explicit-k5.json` | Later frozen source-explicit blind arm; post-freeze target-series coverage is 27/30 positive cases, with all 40 input records retained |
| `runs/retrieval-golden-prefixed-k20.json` | Distinct fixed-prefix arm, 174 records |
| `runs/retrieval-catalog-k5.json` | 1,000 real raw k5 requests with explicit series IDs |
| `runs/retrieval-golden-coverage.json` | Post hoc golden any-reading/all-reading coverage and missing-target metadata; includes untruncated original/prefixed union |
| `runs/retrieval-dev-coverage.json` | Post hoc positive-dev target-series coverage |
| `runs/retrieval-catalog-coverage.json` | Catalog availability/protection coverage and latency summary |
| `runs/retrieval-broad-probe.json` | 15 exploratory natural-language/k10/k20 requests covering 75 distinct returned series |
| `runs/retrieval-first-probe.json` | Initial real-service smoke request |
| `runs/retrieval-api-augmentation-probe.json` / `runs/retrieval-api-cross-series-probe.json` | Actual API supplementation checks, including added DGS2/DGS10 lookups |

The requested batch exports contain **1,936 input records with zero operational
errors**. Supplemental exact lookups mean the API arm can make more than one
search request per input. A finite result or passing transport check is not
evidence of correct metric interpretation.

For the 163 in-catalog golden cases, a complete reading requires every series
used by that reading. Strict coverage requires all series across every admissible
reading, preserving ambiguity; 11 outside-catalog cases are excluded from these
recall denominators. Labels/readings were used only for this post hoc assessment.

| Retrieval arm | At least one complete reading | All alternative readings complete |
| --- | ---: | ---: |
| Raw k5 | 123/163 | 119/163 |
| Raw k20 | 145/163 | 136/163 |
| Actual API augmented k5 | 163/163 | 163/163 |
| Fixed-prefix raw k20 | 141/163 | 134/163 |
| Original k20 + prefixed k20, deduplicated full union | 149/163 | 139/163 |

The union contains 20–37 candidates (mean 24.93); it was not truncated to k20.
API augmentation adds candidates in 44 golden cases, with up to eight returned
candidates. On 30 positive dev cases, target-series coverage is 21/30 for raw k5,
25/30 for raw k20 and 28/30 for the actual API-augmented arm; ten dev abstention
cases are excluded from recall. API augmentation still misses ICSA for dev-08
and BOPGSTB for dev-22.

Catalog availability is 1,000/1,000, with all 1,000 distinct IDs returned and a
median `/search` latency of 5.9 ms. Every catalog result is an exact-ID singleton,
so all 1,000 are intentionally marked `skipped` by the active reranker. This
measures actual index availability and exact-ID protection, not semantic recall,
trained-reranker accuracy or Jev extraction accuracy.

Important nearby-series distinctions remain visible in the metadata: DGS10 is
daily while identically titled WGS10YR is weekly; M2 is discontinued weekly while
M2SL is monthly; PCE is spending while PCEPI is a price index; CPIAUCSL/CPIAUCNS
differ in seasonal adjustment; BOPGTB excludes services while BOPGSTB includes
them; IC4WSA is a moving average while ICSA is the weekly observation. Returning
these related series does not satisfy an exact target-series coverage check.

## Separate follow-up arm: source-explicit identifiers

[explicit_ids.py](explicit_ids.py) adds a bounded, source-only policy shared with
the model's identifier-consistency guard. It recognizes case-insensitive known
IDs inside parentheses or backticks, after `series ID`, and at the start of a
claim (optionally after `the`). A longer reviewed metric phrase suppresses the
leading-token rule: `PCE inflation` does not force PCE and `M2 money supply` does
not force M2. Only pattern strings from `configs/metric_phrases.json` are used for
that suppression; their mapped series are never added. Natural mid-sentence GDP
or PCE words alone do not create identifier constraints. Contradictory prose does
not erase a marked or leading ID; the semantic guard must still handle that
conflict.

The exporter can extend a frozen prior export without rerunning or changing its
original candidate pool. Each missing source ID triggers an actual RAG exact-ID
lookup, whose result/provenance is retained. The following commands created a
distinct `api_as_deployed_plus_source_explicit_ids` arm:

```bash
python.exe experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --augment-export experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-dev-api-k5.json \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-dev-api-explicit-k5.json

python.exe experiments/harel/jev-grounding-v2-2026-11-04/retrieval.py \
  --augment-export experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-golden-api-k5.json \
  --output experiments/harel/jev-grounding-v2-2026-11-04/runs/retrieval-golden-api-explicit-k5.json
```

Both exports preserve every prior candidate and its ordering, retain original
errors, record the base-export/helper/phrase-policy hashes and refuse to overwrite
an existing output. The 40-case dev export adds ICSA for `(icsa)` in dev-08 and
UNRATE for the contradictory leading identifier in dev-38; the 174-case golden
export adds no candidates. These derived exports had zero operational errors
and made two additional exact-ID search requests. The old API exports and their
baseline cohort remain unchanged.

Pass this same new candidate pool to both the unchanged production grounder and
Jev before comparing that arm. Additional candidate availability alone does not
establish a correct interpretation. Ten offline checks in
[test_explicit_ids.py](test_explicit_ids.py) cover case-insensitive markers,
longer-phrase exclusions, contradictory source wording, immutable augmentation,
duplicate prevention, wrong-result rejection and preservation of prior errors.

## Stop or remove only this experiment

The following two commands were executed after the final evaluation. They named
only the two experiment containers. Both containers are now absent; there is
nothing further to stop or remove for this run.

```bash
docker.exe stop antagonist-jev-v2-rag antagonist-jev-v2-chroma
docker.exe rm antagonist-jev-v2-rag antagonist-jev-v2-chroma
```

The network `antagonist-jev-v2`, copied volume `antagonist-jev-v2-chroma`, original
volume `the-antagonist_chroma`, cache `the-antagonist_hf-cache` and model directory
`artifacts/series-reranker-v1` remain available. No network/volume deletion,
`compose down -v` or pruning was performed.
