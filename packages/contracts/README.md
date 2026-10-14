# packages/contracts — shared types, schemas, interfaces

> **TODO — Milestone 2** · Coordinator: Harel · Reviewers: all producers/consumers · Tracker: MS2-004 · SRS §6

A shared dependency, not a deployed service. Python package: `antagonist_contracts` (D08), at `src/antagonist_contracts/`. If the starter's `ef_contracts` v0.1.0 is recovered, port its definitions here as the executable starting point instead of rewriting them.

**To complete for MS2:**
- Adopt/freeze `AnalyzeRequest`, `SeriesCandidate`, `ClaimSpec`, `Observation`, `Calculation`, `ClaimResult`, `AnalysisResponse`, and `SnapshotManifest`.
- Interfaces: `SeriesRetriever`, `ClaimGrounder`, `ObservationClient` (fetches from FRED at analysis time, D14; renamed from `ObservationStore` pending MS2-004), `QuantitativeVerifier`.
- Approve the reason-code enum, execution modes, and API error shapes.
- Add index-manifest and model-manifest schemas.
- Every schema change updates the Python models, generated JSON schema, examples, producer/consumer tests, and frontend handling in one PR.

**Future milestone:** `CONFLICTING` verdict, discussion/claim-span objects, evidence package/graph and agent case schemas.
