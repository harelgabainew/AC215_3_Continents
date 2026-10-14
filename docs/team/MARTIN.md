# Martin — workstream

> **TODO — Milestone 2** · WP3, WP4 (+ WP6 API orchestration + verifier, per D01)

FRED metadata acquisition/preprocessing, metadata/chunking, embeddings, Chroma, and retrieval, plus the client that fetches observations from FRED at analysis time. Observations are not downloaded or stored, and point-in-time vintages are out of scope ([D14](../decisions/D14-metadata-only-ingestion.md)). Proposed: API orchestration and the deterministic verifier. Record handoffs: catalog and observation client → Harel; `SeriesCandidate[]` → API.
