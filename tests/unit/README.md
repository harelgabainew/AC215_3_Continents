# Unit and component checks

The implemented suites cover:

- Jev transport validation, bounds and failures; factual relationship gates and runtime import boundaries.
- Historical reference rule grounding and compositional meanings; shared calendars and numerical examples.
- Exact verification, observation acquisition, provenance and failure/abstention behavior.
- Retrieval compatibility, metadata normalization/chunking, ingestion and reranker ordering/fallback.
- API/RAG structured logging and sanitized provider failures.
- Grounding and golden-evaluation scoring, denominators and immutable dataset handling.

Use the [root test guide](../README.md). API and RAG Docker test targets select
their own suites and dependencies; an unrestricted root pytest command is not
the documented replacement for those environments.

`test_claim_contracts.py` and `test_fred_normalization.py` are comment-only stubs
and collect no tests. Executable shared-contract checks live under
[contracts](../contracts/README.md); actual FRED/client checks exist in the other
implemented suites. File counts and synthetic regressions are not independent
model-quality or live-provider evidence.
