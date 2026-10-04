# services/pipeline — ingestion, preprocessing, indexing, retrieval

> **TODO — Milestone 2** · Owner: Martin · Reviewers: Harel, Pam · Tracker: MS2-009 – MS2-013 · SRS: REQ-DAT-001–007, REQ-RET-001–004

A one-shot, repeatable job plus reusable retrieval and observation-lookup adapters that the API imports. Importing it must not trigger ingestion.

**To complete for MS2:**
- Reviewed FRED catalog: start with one monthly indicator and exact point comparisons (D02). The starter's `UNRATE`/`CPIAUCSL`/`GDPC1`/`FEDFUNDS` list is a **candidate**, not reviewed.
- Real acquisition with bounded retries; clear failure on missing key or malformed or incomplete data.
- Raw responses saved separately from normalized metadata/observations; missing stays missing.
- Snapshot manifest (time, series/periods, schema/code versions, files, hashes, counts) published only after validation; no secrets.
- Idempotent re-runs; changed source → new snapshot ID.
- Exact `ObservationStore` lookup by series + period + snapshot.
- Metadata documents/chunks (documented policy), embeddings, persistent Chroma collection, index manifest.
- `SeriesRetriever` returning candidates with score type and provenance; save one genuine query→context artifact + logs.
- Source-use/attribution review recorded (REQ-DAT-007).

**Future milestone:** Census/USAspending and other adapters (FUT-004), vintage-aware retrieval, `live` mode, shared evidence-expansion requests from agents (FUT-003).
