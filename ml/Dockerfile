FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY packages/contracts/pyproject.toml packages/contracts/pyproject.toml
COPY packages/contracts/src packages/contracts/src
COPY ml/pyproject.toml ml/uv.lock ml/
COPY ml/src ml/src
COPY configs configs
RUN uv sync --project ml --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH"
CMD ["python", "-m", "antagonist_ml.training.export_reranker", "--help"]

FROM runtime AS ere-tests
RUN uv sync --project ml --locked --extra ere
COPY packages/contracts/schemas packages/contracts/schemas
COPY tests tests
COPY pytest.ini pytest.ini
COPY scripts/test_lanes.py scripts/test_lanes.py
CMD ["python", "scripts/test_lanes.py", "run", "ml-ere"]

FROM runtime AS tests
RUN uv sync --project ml --locked
COPY packages/contracts/schemas packages/contracts/schemas
COPY tests tests
COPY pytest.ini pytest.ini
COPY scripts/test_lanes.py scripts/test_lanes.py
CMD ["python", "scripts/test_lanes.py", "run", "ml"]
