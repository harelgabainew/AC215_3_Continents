# services/api — HTTP API, orchestration, verifier

> **TODO — Milestone 2** · Lead: **Martin (D01)** · Reviewer: Harel (semantics/integration), Pam (runtime) · Tracker: MS2-019, MS2-020 · SRS: REQ-API-*, REQ-VER-*, REQ-IN-001–004

Long-running FastAPI service. It validates requests, orchestrates retrieval → grounding → exact observation request to FRED (D14) → deterministic verification, and returns a versioned `AnalysisResponse`.

**To complete for MS2:**
- `GET /api/v1/health` (liveness), `GET /api/v1/ready` (real-analysis readiness with a reason; 503 until ready), `POST /api/v1/analyze`.
- Accept only implemented modes; reject `input_type=discussion` with an unsupported-capability response until REQ-IN-005.
- Keep error classes distinct: 422 validation, 501 unimplemented, 503 dependency/not-ready, 200 including semantic abstention.
- Deterministic verifier: exact point comparisons first (higher/lower/unchanged); further operators only behind approved gates (SRS §7).
- Abstention reason codes; technical failures never become `REFUTED`.
- Readiness checks index/model/verifier compatibility and FRED access (`FRED_API_KEY` present, provider reachable); no hidden fixture fallback.
- FRED unavailable, timeout, or rate limit at analysis time → 503, never a verdict.
- Run logging: run ID, stage durations, versions, outcome; no secrets or unnecessary user text.
- Call the grounding **inference interface**, never a notebook; disclose rule-based vs trained vs fixture.

**Future milestone:** agent orchestration over the shared evidence package (FUT-003), discussion/partial-result semantics (FUT-002), `CONFLICTING` verdict (REQ-VER-007), queue/async API only if measured demand justifies it.
