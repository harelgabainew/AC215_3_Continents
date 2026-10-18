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

FROM runtime AS tests
RUN uv sync --project ml --locked
COPY tests tests
COPY pytest.ini pytest.ini
CMD ["python", "-m", "pytest", "-q", "tests/ml"]
