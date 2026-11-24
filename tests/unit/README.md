# Unit and component checks

The implemented suites cover:

- Jev transport validation, bounds and failures; factual relationship gates and runtime import boundaries.
- Historical reference rule grounding and compositional meanings; shared calendars and numerical examples.
- Exact verification, observation acquisition, provenance and failure/abstention behavior.
- Retrieval compatibility, metadata normalization/chunking, ingestion and reranker ordering/fallback.
- API/RAG structured logging and sanitized provider failures.
- Firebase token/verified-Google-email allowlist and CORS with local keys, plus mocked Cloud Run RAG/ERE identity-token clients and request-ID forwarding; not live cloud IAM checks.
- Optional ERE exact-profile mapping, shared deadlines, report reuse and failure isolation after factual gates.
- Grounding and golden-evaluation scoring, denominators and immutable dataset handling.

Offline edge-case suites added by area (see the [test map](../README.md#test-map)):

- Discussion: classification bounds and replay validation, Cloud Tasks outbox dispatch and reconcile, stage runner and repository selection, private worker routes and job-store failure behavior.
- Jev and verifier: check construction and periods, exact compositional verifier edges, explicit series IDs and literal dates, grounding-compiler branches and model-extraction decoding.
- Claim/analysis contract validation rules (`test_claim_contracts.py`) and FRED metadata/observation normalization edges (`test_fred_normalization.py`).
- Bounded ERE client failure edges (`test_ere_client_edges.py`).
- Tooling: `test_test_lanes.py` (every test file has one lane), `test_coverage_report.py` (PR coverage report rendering) and `test_post_deploy_smoke.py` (post-deploy smoke script against a local HTTP server).

Use the [root test guide](../README.md). Every `tests/unit` file runs in the `api`
Docker lane unless `scripts/test_lanes.py` claims it for another lane (the RAG files
`test_fred.py`, `test_cleaning.py`, `test_chroma_store.py`, `test_rag_api.py`,
`test_reranker.py`, `test_ingest.py` and `test_rag_logging.py` run in `rag`). A new
file here needs no registration; `python scripts/test_lanes.py check` verifies it. An
unrestricted root pytest command is not the documented replacement for those
environments.

`test_claim_contracts.py` and `test_fred_normalization.py` were comment-only stubs in
earlier revisions and are now executable. Executable shared-contract checks that
span statements, Discussion/ERE envelopes and schema drift remain under
[contracts](../contracts/README.md). File counts and synthetic regressions are not
independent model-quality or live-provider evidence.
