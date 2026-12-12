# Layer order matters for build time. `deps` (interpreter, uv, locked dependencies)
# changes only with pyproject.toml/uv.lock. `model` downloads the ~1.6 GB embedding
# model from only the files prefetch_model.py imports, so editing api.py, the
# reranker, ingest.py and so on does not re-download it. `runtime` adds all the
# service code on top of `deps`.
FROM python:3.14-slim AS deps
# Bump after OS security review: an unchanged apt RUN reuses old packages.
ARG OS_SECURITY_REFRESH=2026-12-12
# Refresh distro security fixes; runtime installs use uv, not global pip/setuptools.
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y pip setuptools
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY services/rag_api/pyproject.toml services/rag_api/uv.lock services/rag_api/
RUN uv sync --project services/rag_api --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app"

FROM deps AS runtime
COPY services/rag_api/*.py services/rag_api/
COPY configs/fred_catalog.json configs/fred_catalog.json
COPY configs/fred_catalog_schema.py configs/fred_catalog_schema.py
COPY configs/series_identifiers.py configs/metric_phrases.json configs/
COPY configs/catalog.yaml configs/catalog.yaml
COPY configs/chunking_policy.yaml configs/chunking_policy.yaml
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "services.rag_api.api:app", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]

# Google Cloud image (Cloud Run service and ingest job): the pinned embedding
# model is baked in so instances never download it. Downloading on each cold
# start took ~62 s (past the API's 60 s RAG timeout) and parallel instances were
# rate limited (HTTP 429) by Hugging Face. Compose and CI keep `runtime`, which
# uses the hf-cache volume instead.
#
# The download runs in its own stage with only the modules prefetch_model.py
# imports (chroma_store -> catalog -> configs/fred_catalog_schema, chunking ->
# cleaning; logger) and the configs they read at import time. Keep this list in
# step with those imports. A change to any of them (an index input) re-downloads
# the model; a change to any other service file does not.
FROM deps AS model
ENV HF_HOME=/app/hf-cache
COPY services/rag_api/prefetch_model.py services/rag_api/chroma_store.py services/rag_api/catalog.py services/rag_api/chunking.py services/rag_api/cleaning.py services/rag_api/logger.py services/rag_api/
COPY configs/fred_catalog.json configs/fred_catalog.json
COPY configs/fred_catalog_schema.py configs/fred_catalog_schema.py
COPY configs/series_identifiers.py configs/metric_phrases.json configs/
COPY configs/catalog.yaml configs/catalog.yaml
COPY configs/chunking_policy.yaml configs/chunking_policy.yaml
RUN python -m services.rag_api.prefetch_model

FROM runtime AS cloudrun
ENV HF_HOME=/app/hf-cache
COPY --from=model /app/hf-cache /app/hf-cache
# Set after the model stage so only the build contacts Hugging Face; at runtime a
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
COPY pytest.ini pytest.ini
COPY scripts/run_backend_coverage.py scripts/test_lanes.py scripts/
CMD ["python", "scripts/test_lanes.py", "run", "rag"]
