# Integration checks

| File | Boundary and execution requirements |
|---|---|
| `test_analysis_pipeline.py` | Real API, parser and verifier with external retrieval/FRED dependencies mocked; included in the API test image |
| `test_chunked_store.py` | Real temporary Chroma with deterministic fake embeddings; included in the RAG test image |
| `test_catalog_retrieval.py` | Running RAG and real embeddings/index; opt in with `ANTAGONIST_LIVE_TESTS=1` |
| `test_reranker_runtime.py` | Real exported checkpoint parity/evaluation; requires `RERANKER_TEST_MODEL_PATH`, with `RERANKER_EVALUATION_INPUT` for the frozen evaluation case |

`test_retrieval_pipeline.py` remains a comment-only scaffold and collects no
tests. The real-model suite skips without its required local artifacts; ordinary
CI does not establish live-provider or real-weight quality.

Use the [root test guide](../README.md) for the separate API/RAG Docker commands,
live opt-in and artifact-dependent checks. The isolated browser → Nginx → API
integration lives in `../frontend_integration/` and uses synthetic external
sources; it is distinct from live RAG/FRED checks.
