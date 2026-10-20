FROM python:3.14-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY services/rag_api/pyproject.toml services/rag_api/uv.lock services/rag_api/
RUN uv sync --project services/rag_api --locked --no-dev
COPY services/rag_api services/rag_api
COPY configs/fred_catalog.json configs/fred_catalog.json
COPY configs/catalog.yaml configs/catalog.yaml
COPY configs/chunking_policy.yaml configs/chunking_policy.yaml
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app"
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "services.rag_api.api:app", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]

FROM runtime AS tests
RUN uv sync --project services/rag_api --locked
COPY tests tests
CMD ["python", "-m", "pytest", "-q", "tests/unit/test_fred.py", "tests/unit/test_cleaning.py", "tests/unit/test_chroma_store.py", "tests/unit/test_rag_api.py", "tests/unit/test_reranker.py", "tests/unit/test_ingest.py", "tests/unit/test_rag_logging.py", "tests/integration/test_chunked_store.py", "tests/integration/test_reranker_runtime.py"]
