# Data card — FRED metadata index and catalog

Owner: Martin (catalog/source review), Harel (model datasets). Updated October 19,
2026. November 4 adds current-topology and proposed-MS3 navigation without
changing that recorded evidence. Source-use/redistribution review and independent
human annotation remain separate acceptance work.

The committed [catalog](../../configs/fred_catalog.json) contains metadata for
1,000 FRED series. The current document policy produces 1,288 chunks; ingestion
stores their metadata/documents/embeddings in Chroma. Live analysis fetches
bounded observations and does not persist a numerical history. Values reflect
FRED's publication at retrieval time and can be revised; this is not a historical
as-of service. See [retrieval and ingestion](../../services/rag_api/README.md).

## Raw, cleaned and derived versions

| Stage | Contents and version identity |
|---|---|
| Raw metadata input | The committed `configs/fred_catalog.json` snapshot (`fred-popular-1000-2026-10-15`), including original provider notes and metadata fields. Its SHA-256 is `413ed9a86f179cefee195495f59e18a2bb97d366f831a15d04bcbc2e4cddf62d`. It is a selected metadata snapshot, not every raw HTTP response or a numerical observation history. |
| Cleaned/chunked documents | [Cleaning code](../../services/rag_api/cleaning.py) removes links, HTML and selected boilerplate; [chunking code](../../services/rag_api/chunking.py) adds metadata headers and splits notes at sentence boundaries under the [policy](../../configs/chunking_policy.yaml). The current document version is `sentence-notes120-overlap1-v2`. Documents, chunk IDs and metadata are stored in Chroma, not a separate cleaned-data export. Git versions the transformations. |
| Embeddings/index | `google/embeddinggemma-2` at revision `914f7f89142e33e77833254d9c9b90c3cef7303b`. Chroma collection identity includes the raw-catalog fingerprint, encoder revision and document/chunking policy. This encoder is separate from the trained MiniLM reranker. |
| Restorable snapshot | [DVC pointer](../../data/index-backup.dvc) plus the committed [remote configuration](../../.dvc/config). The complete database and its explanatory manifest are stored in private `gs://dvc-the-antagonist/dvc`; only the pointer/configuration are in Git. |

The current DVC directory fingerprint is `42008093737bbe982d1e755c7c496cc6.dir`:
seven files and 12,425,405 bytes, including six database files and
`manifest.json`. The manifest records the catalog hash, encoder revision,
document version, backup time and checkout. It does not establish the original
ingestion commit. The snapshot excludes encoder/reranker weights, credentials
and live FRED observation histories.

The separately versioned [MiniLM release](../milestones/ms2/evidence/harel-2026-10-18/H1-model-handoff.md)
is `series-reranker-v1`, with model identity `cross-encoder-16cd8f0835fdc919`
and serving policy `preserve-rules-dollar-basis-v2`. Its weights are not part of
the Chroma snapshot.

The [recovery runbook](../../infra/runbooks/restore.md) covers individual Google
authentication, bucket access, download, consistent backup creation and isolated
restoration. The [October 19 evidence](../milestones/ms2/evidence/dvc-restore-2026-10-19.json)
records a GCS download into an empty independent DVC cache, a fresh-volume
restore without ingestion, 1,000 series/1,288 chunks, exact lookup and semantic
retrieval matching an ephemeral copy of the original database. This is not an
independent retrieval-quality benchmark or a cold-machine rehearsal.

## Current storage boundary and proposed MS3 data

Compose now uses a separate Chroma server with its volume at `/data`; use the
[current restore runbook](../../infra/runbooks/restore.md) for that topology.
The October 19 restore account above remains its original evidence, not a new
server-mode restore performed during this documentation update.

The [MS3 data plan](../milestones/ms3/PLAN_ms3_v2.md#8-ere-data-experiments-and-artifacts)
proposes numerical histories, chronological splits and ERE artifacts. The
[November 6 pilot](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) now
freezes seven monthly FRED histories for January 2000–September 2025, with raw
SHA-256 identities and acquisition/vintage metadata. Its fitted selection bundle
is served read-only; requests do not retrain it or fetch a full history. Bulk
histories and original runnable bundle were local at that checkpoint. The later
[November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents a Vertex-generated GCS bundle and Cloud Run loading, not independent
recovery of the original local snapshot/bundle or the prepared DVC candidates.
The current [inventory](../data-inventory.md) and
[review handoff](../milestones/ms3/ERE_MARTIN_REVIEW.md) identify these separately
from the Chroma snapshot and historical MiniLM data. No chronological held-out
forecast evaluation or all-catalog numerical corpus is established by this pilot.
The [argument-data plan](../milestones/ms3/PLAN_ms3_v2.md#9-synthetic-argument-data-and-extraction-evaluation)
now has development source-span/link cases in `golden_dataset/arguments/` and
recordings in `tests/fixtures/jev/`; fresh independent review remains open.
The ERE snapshot/selection/validation pipeline is implemented and has a successful
cloud run. The separate [Vertex/W&B training experiment](../../experiments/pam/reranker-vertex-ai/README.md)
records six runs on the existing frozen reranker data; ERE forecasting evaluation
remains unfinished. Normal
argument requests still do not persist a numerical history.

## Training and evaluation data

Recorded training and evaluation evidence is different from runtime storage:

- [Grounding development cases](../../ml/data/evaluation/README.md) contain 30
  developer-authored regression examples, not held-out model evaluation.
- [Compositional golden integration](../../golden_dataset/integration-report-2026-10-18.md)
  records expanded reviewed operations and saved FRED evidence. The 174 claims
  remain reused team-authored development material.

- [Retired selector/verdict baseline](retired-models.md) preserves its
  synthetic origins, source observations and grouped splits.
- [Golden claims](../../golden_dataset/README.md) are team-authored and checked
  against FRED; they are not naturally sampled user claims.
- [Semantic-grounding data](../../experiments/harel/semantic-grounding-2026-10/data/README.md)
  records metadata-derived development examples, a separately agent-authored
  challenge, copied golden claims and actual official excerpts with agent labels.
  Its manifests and audit document source/split hashes and known inconsistencies.

The shadow and active integrations reuse the experiment's frozen evaluation inputs. Small
sanitized reports and parity fixtures are tracked. Model weights have a separate
versioned release; the DVC Chroma snapshot now has team-accessible remote storage.
Publishing data or results does not imply completed source-rights review or
independent annotation approval.
