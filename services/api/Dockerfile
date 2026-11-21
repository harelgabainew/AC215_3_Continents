FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY packages/contracts/pyproject.toml packages/contracts/pyproject.toml
COPY packages/contracts/src packages/contracts/src
COPY ml/pyproject.toml ml/uv.lock ml/
COPY ml/src ml/src
COPY configs configs
COPY services/api/pyproject.toml services/api/uv.lock services/api/
COPY services/api/src services/api/src
RUN uv sync --project services/api --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app/services/api/src"
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "antagonist_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

FROM runtime AS tests
RUN uv sync --project services/api --locked
COPY packages/contracts/schemas packages/contracts/schemas
COPY packages/contracts/examples packages/contracts/examples
COPY ml/data/evaluation ml/data/evaluation
COPY ml/data/examples ml/data/examples
COPY tests tests
COPY pytest.ini pytest.ini
COPY scripts scripts
COPY services/rag_api/fred.py services/rag_api/fred.py
COPY services/rag_api/cleaning.py services/rag_api/cleaning.py
COPY golden_dataset golden_dataset
CMD ["python", "-m", "pytest", "-q", "tests/unit", "--ignore=tests/unit/test_chroma_store.py", "--ignore=tests/unit/test_rag_api.py", "--ignore=tests/unit/test_reranker.py", "--ignore=tests/unit/test_ingest.py", "--ignore=tests/unit/test_rag_logging.py", "tests/contracts", "tests/integration/test_analysis_pipeline.py", "tests/integration/test_argument_pipeline.py", "tests/integration/test_argument_ere.py", "tests/integration/test_discussion_api.py", "tests/integration/test_discussion_jobs.py", "tests/integration/test_discussion_pipeline.py", "tests/integration/test_discussion_validation_continuation.py", "golden_dataset/test_application.py"]
