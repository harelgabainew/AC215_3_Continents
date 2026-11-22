FROM python:3.14-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY services/rag_api/pyproject.toml services/rag_api/uv.lock services/rag_api/
RUN uv sync --project services/rag_api --locked --no-dev
COPY services/rag_api/*.py services/rag_api/
COPY configs/fred_catalog.json configs/fred_catalog.json
COPY configs/fred_catalog_schema.py configs/fred_catalog_schema.py
COPY configs/catalog.yaml configs/catalog.yaml
COPY configs/chunking_policy.yaml configs/chunking_policy.yaml
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app"
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "services.rag_api.api:app", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]

# Google Cloud image (Cloud Run service and ingest job): the pinned embedding
# model is baked in so instances never download it. Downloading on each cold
# start took ~62 s (past the API's 60 s RAG timeout) and parallel instances were
# rate limited (HTTP 429) by Hugging Face. Compose and CI keep `runtime`, which
# uses the hf-cache volume instead.
FROM runtime AS cloudrun
ENV HF_HOME=/app/hf-cache
RUN python -m services.rag_api.prefetch_model
# Set after the prefetch so only the build contacts Hugging Face; at runtime a
# missing file fails fast instead of downloading.
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1

# Explicit model-only promotion context; normal cloudrun/ingest stays unchanged.
# Build with --build-context reranker-artifact=<verified export directory> and
# --build-arg RERANKER_MANIFEST_SHA256=<approved manifest hash>.
FROM cloudrun AS cloudrun-reranker
ARG RERANKER_MANIFEST_SHA256
COPY --from=reranker-artifact manifest.json model.safetensors config.json config_sentence_transformers.json modules.json sentence_bert_config.json tokenizer.json tokenizer_config.json /app/artifacts/series-reranker-v1/
RUN python -c "import hashlib, os; from pathlib import Path; from services.rag_api.reranker import validate_artifact; from services.rag_api.chroma_store import REVISION; p=Path('/app/artifacts/series-reranker-v1'); expected=os.environ.get('RERANKER_MANIFEST_SHA256', ''); assert len(expected)==64 and hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest()==expected, 'Reranker manifest does not match the approved digest'; validate_artifact(p, REVISION)"
ENV RERANKER_MODEL_PATH=/app/artifacts/series-reranker-v1

FROM runtime AS tests
RUN uv sync --project services/rag_api --locked
COPY tests tests
COPY scripts/run_backend_coverage.py scripts/run_backend_coverage.py
CMD ["python", "-m", "pytest", "-q", "tests/unit/test_fred.py", "tests/unit/test_cleaning.py", "tests/unit/test_chroma_store.py", "tests/unit/test_rag_api.py", "tests/unit/test_reranker.py", "tests/unit/test_ingest.py", "tests/unit/test_rag_logging.py", "tests/integration/test_chunked_store.py", "tests/integration/test_reranker_runtime.py"]
