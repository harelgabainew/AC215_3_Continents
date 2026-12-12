# Build from the repository root. Mirrors experiments/harel/semantic-grounding-2026-10/Dockerfile.
# TORCH selects the torch build from the shared lock: cpu (default) or cu129.
FROM python:3.13-slim AS environment
ARG TORCH=cpu
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    HF_HOME=/cache/huggingface \
    TOKENIZERS_PARALLELISM=false \
    WANDB_DIR=/tmp
# Vertex AI mounts the host NVIDIA driver here but does not add it to the loader
# path; NVIDIA's CUDA base images set this. Absent on CPU machines, so harmless there.
ENV LD_LIBRARY_PATH=/usr/local/nvidia/lib64
COPY packages/contracts packages/contracts
COPY ml/pyproject.toml ml/pyproject.toml
COPY ml/src ml/src
COPY configs configs
COPY services/rag_api/catalog.py services/rag_api/chunking.py services/rag_api/cleaning.py services/rag_api/
COPY experiments/pam/reranker-vertex-ai/pyproject.toml experiments/pam/reranker-vertex-ai/uv.lock experiments/pam/reranker-vertex-ai/
RUN uv sync --project experiments/pam/reranker-vertex-ai --locked --no-dev --extra ${TORCH}
# Harel's shared code and frozen data, unchanged.
COPY experiments/harel/semantic-grounding-2026-10/retrieval.py experiments/harel/semantic-grounding-2026-10/
COPY experiments/harel/semantic-grounding-2026-10/data/development.jsonl experiments/harel/semantic-grounding-2026-10/data/manifest.json experiments/harel/semantic-grounding-2026-10/data/
COPY experiments/pam/reranker-vertex-ai/train_reranker.py experiments/pam/reranker-vertex-ai/cache_models.py experiments/pam/reranker-vertex-ai/
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app:/app/experiments/pam/reranker-vertex-ai"
# Vertex AI pipeline steps run as `python -m reranker_pipeline_steps.<step>` from /app.
COPY experiments/pam/reranker-vertex-ai/vertexpipeline/reranker_pipeline_steps reranker_pipeline_steps
ENTRYPOINT ["python", "experiments/pam/reranker-vertex-ai/train_reranker.py"]
CMD ["--help"]

FROM environment AS runtime
# Training uses pinned, baked models; offline unit tests need no model download.
RUN python experiments/pam/reranker-vertex-ai/cache_models.py

FROM environment AS tests
ARG TORCH=cpu
RUN uv sync --project experiments/pam/reranker-vertex-ai --locked --extra ${TORCH}
COPY experiments/pam/reranker-vertex-ai/tests experiments/pam/reranker-vertex-ai/tests
COPY experiments/pam/reranker-vertex-ai/vertexpipeline/reranker_pipeline_steps experiments/pam/reranker-vertex-ai/vertexpipeline/reranker_pipeline_steps
COPY experiments/pam/reranker-vertex-ai/vertexpipeline/tests experiments/pam/reranker-vertex-ai/vertexpipeline/tests
ENTRYPOINT ["python", "-m", "pytest", "-q"]
CMD ["experiments/pam/reranker-vertex-ai/tests", "experiments/pam/reranker-vertex-ai/vertexpipeline/tests"]
