FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY packages/contracts packages/contracts
COPY ml ml
COPY configs configs
COPY services/api services/api
RUN uv sync --project services/api --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app/services/api/src"
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "antagonist_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

FROM runtime AS tests
RUN uv sync --project services/api --locked
COPY tests tests
COPY pytest.ini pytest.ini
COPY scripts scripts
COPY services/rag_api/fred.py services/rag_api/fred.py
COPY services/rag_api/cleaning.py services/rag_api/cleaning.py
COPY golden_dataset golden_dataset
CMD ["python", "-m", "pytest", "-q", "tests/unit", "--ignore=tests/unit/test_chroma_store.py", "--ignore=tests/unit/test_rag_api.py", "--ignore=tests/unit/test_reranker.py", "--ignore=tests/unit/test_ingest.py", "--ignore=tests/unit/test_rag_logging.py", "tests/contracts", "tests/integration/test_analysis_pipeline.py", "tests/integration/test_argument_pipeline.py", "tests/integration/test_argument_ere.py", "golden_dataset/test_application.py"]
