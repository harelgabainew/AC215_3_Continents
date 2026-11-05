FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY packages/contracts packages/contracts
COPY ml ml
COPY configs configs
RUN uv sync --project ml --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH"
CMD ["python", "-m", "antagonist_ml.training.export_reranker", "--help"]

FROM runtime AS ere
RUN uv sync --project ml --locked --extra ere --no-dev
CMD ["python", "-m", "antagonist_ml.ere.runner", "--help"]

FROM ere AS ere-tests
RUN uv sync --project ml --locked --extra ere
COPY tests tests
COPY pytest.ini pytest.ini
CMD ["python", "-m", "pytest", "-q", "tests/ml/test_ere_features.py", "tests/ml/test_ere_selection.py", "tests/ml/test_ere_history.py", "tests/ml/test_ere_runner.py"]

FROM runtime AS tests
RUN uv sync --project ml --locked
COPY tests tests
COPY pytest.ini pytest.ini
CMD ["python", "-m", "pytest", "-q", "tests/ml", "--ignore=tests/ml/test_ere_features.py", "--ignore=tests/ml/test_ere_selection.py", "--ignore=tests/ml/test_ere_history.py", "--ignore=tests/ml/test_ere_runner.py"]
