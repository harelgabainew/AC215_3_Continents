# services/pipeline — ingestion, preprocessing, indexing, retrieval

> **TODO — Milestone 2** · Owner: Martin · Reviewers: Harel, Pam · Tracker: MS2-009 – MS2-013 · SRS: REQ-DAT-001–007, REQ-RET-001–004

A one-shot, repeatable **metadata** job plus reusable retrieval and analysis-time FRED observation adapters that the API imports. Observations are never downloaded or stored ([D14](../../docs/decisions/D14-metadata-only-ingestion.md)). Importing it must not trigger ingestion.

**To complete for MS2:**
- Reviewed FRED catalog: start with one monthly indicator and exact point comparisons (D02). The starter's `UNRATE`/`CPIAUCSL`/`GDPC1`/`FEDFUNDS` list is a **candidate**, not reviewed.
- Real metadata acquisition with bounded retries; clear failure on missing key or malformed or incomplete data.
- Metadata cleaned in memory and written straight to Chroma; no raw files, normalized files, snapshots, or manifests. No secrets stored.
- Idempotent re-runs: records are upserted by series ID.
- `ObservationClient` that requests exact series + dates from FRED at analysis time, records retrieval time and realtime range, keeps missing as missing, and raises operational errors on failure.
- Metadata documents (documented policy in `configs/chunking_policy.yaml`), embeddings, persistent Chroma collection named after the embedding model.
- `SeriesRetriever` returning candidates with score type and provenance; save one genuine query→context artifact + logs.
- Source-use/attribution review recorded (REQ-DAT-007).

**Out of scope (D14):** local observation store, point-in-time/vintage reconstruction, data snapshots and manifests.

**Future milestone:** Census/USAspending and other adapters (FUT-004), shared evidence-expansion requests from agents (FUT-003).
