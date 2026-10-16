FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY packages/contracts packages/contracts
COPY ml ml
COPY configs configs
COPY services/api/src services/api/src
RUN uv sync --project ml --locked --extra training --no-dev
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app/services/api/src"
CMD ["python", "-m", "antagonist_ml.training.train", "--rag-url", "http://rag_api:8001"]

FROM runtime AS tests
RUN uv sync --project ml --locked --extra training
COPY tests tests
COPY pytest.ini pytest.ini
CMD ["python", "-m", "pytest", "-q", "tests/ml"]
