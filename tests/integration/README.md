# Integration checks

Every file here must be assigned in `scripts/test_lanes.py`; the Lane column shows
where ([lane guide](../README.md#lint-test-lanes-and-local-gates)). Adding a file
without assigning it fails `python scripts/test_lanes.py check`.

| File | Lane | Boundary and execution requirements |
|---|---|---|
| `test_analysis_pipeline.py` | `api` | Historical MS2 reference API/parser plus shared verifier, with external dependencies mocked |
| `test_argument_pipeline.py` | `api` | Production argument extraction, context, typed grounding and verification with recorded providers; partial failures, cancellation and route coverage; included in API image |
| `test_argument_ere.py` | `api` | Optional report attachment after factual gates, exact-profile mapping and preserved factual results on ERE failures; synthetic report/client inputs, not a live forecasting evaluation; included in API image |
| `test_discussion_*.py` (four files) | `api` | Production Discussion API, job, pipeline and validation-continuation checks with offline fakes; included in API image |
| `test_chunked_store.py` | `rag` | Real temporary Chroma with deterministic fake embeddings; included in the RAG test image |
| `test_retrieval_pipeline.py` | `rag` | Catalog to chunks to real temporary Chroma to retrieval with a deterministic fake encoder, including resumable ingest and RAG API readiness; offline, included in the RAG test image |
| `test_catalog_retrieval.py` | `LIVE_ONLY` | Running RAG and real embeddings/index; opt in with `ANTAGONIST_LIVE_TESTS=1` |
| `test_reranker_runtime.py` | `rag` | Real exported checkpoint parity/evaluation; requires `RERANKER_TEST_MODEL_PATH`, with `RERANKER_EVALUATION_INPUT` for the frozen evaluation case |

`test_retrieval_pipeline.py` was a comment-only scaffold in earlier revisions and is
now an executable offline test. Its fake encoder follows word overlap, so it does not
measure real embedding quality. The real-model suite skips without its required local
artifacts (`pytest.ini` prints the skip reason); ordinary CI does not establish
live-provider or real-weight quality.

Use the [root test guide](../README.md) for the separate API/RAG Docker commands,
live opt-in and artifact-dependent checks. The isolated browser → Nginx → API
integration lives in `../frontend_integration/` and uses recorded Jev/FRED responses with controlled retrieval; it is distinct from live RAG/FRED checks.
