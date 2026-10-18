# Data card — FRED metadata index and catalog

Owner: Martin (catalog/source review), Harel (model datasets). Updated October 17,
2026. Source-use/redistribution review and independent human annotation remain
separate acceptance work.

The committed [catalog](../../configs/fred_catalog.json) contains metadata for
1,000 FRED series. The current document policy produces 1,288 chunks; ingestion
stores their metadata/documents/embeddings in Chroma. Live analysis fetches
bounded observations and does not persist a numerical history. Values reflect
FRED's publication at retrieval time and can be revised; this is not a historical
as-of service. See [retrieval and ingestion](../../services/rag_api/README.md).

Recorded training and evaluation evidence is different from runtime storage:

- [Retired selector/verdict baseline](retired-models.md) preserves its
  synthetic origins, source observations and grouped splits.
- [Golden claims](../../golden_dataset/README.md) are team-authored and checked
  against FRED; they are not naturally sampled user claims.
- [Semantic-grounding data](../../experiments/harel/semantic-grounding-2026-10/data/README.md)
  records metadata-derived development examples, a separately agent-authored
  challenge, copied golden claims and actual official excerpts with agent labels.
  Its manifests and audit document source/split hashes and known inconsistencies.

The shadow and active integrations reuse the experiment's frozen evaluation inputs. Small
sanitized reports and parity fixtures are tracked; weights and full runtime
snapshots remain local. Publishing data or results does not imply completed
source-rights review or independent annotation approval.
