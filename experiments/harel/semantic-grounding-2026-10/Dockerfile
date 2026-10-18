FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    HF_HOME=/cache/huggingface \
    TOKENIZERS_PARALLELISM=false
COPY packages/contracts packages/contracts
COPY ml/pyproject.toml ml/pyproject.toml
COPY ml/src ml/src
COPY configs configs
COPY services/rag_api/catalog.py services/rag_api/chunking.py services/rag_api/cleaning.py services/rag_api/
COPY experiments/harel/semantic-grounding-2026-10/pyproject.toml experiments/harel/semantic-grounding-2026-10/uv.lock experiments/harel/semantic-grounding-2026-10/
RUN uv sync --project experiments/harel/semantic-grounding-2026-10 --locked --no-dev
COPY experiments/harel/semantic-grounding-2026-10/retrieval.py experiments/harel/semantic-grounding-2026-10/train_reranker.py experiments/harel/semantic-grounding-2026-10/
COPY experiments/harel/semantic-grounding-2026-10/data/development.jsonl experiments/harel/semantic-grounding-2026-10/data/manifest.json experiments/harel/semantic-grounding-2026-10/data/
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app"
ENTRYPOINT ["python", "experiments/harel/semantic-grounding-2026-10/train_reranker.py"]
CMD ["--help"]

FROM runtime AS tests
RUN uv sync --project experiments/harel/semantic-grounding-2026-10 --locked
COPY experiments/harel/semantic-grounding-2026-10/tests experiments/harel/semantic-grounding-2026-10/tests
ENTRYPOINT ["python", "-m", "pytest", "-q"]
CMD ["experiments/harel/semantic-grounding-2026-10/tests"]
