FROM python:3.13-slim AS runtime
# Bump after OS security review: an unchanged apt RUN reuses old packages.
ARG OS_SECURITY_REFRESH=2026-12-12
# Refresh distro security fixes; runtime installs use uv, not global pip/setuptools.
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y pip setuptools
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

FROM runtime AS ere
RUN uv sync --project ml --locked --extra ere --no-dev
CMD ["python", "-m", "antagonist_ml.ere.runner", "--help"]

FROM ere AS ere-tests
RUN uv sync --project ml --locked --extra ere
COPY packages/contracts/schemas packages/contracts/schemas
COPY tests tests
COPY pytest.ini pytest.ini
COPY scripts/test_lanes.py scripts/test_lanes.py
CMD ["python", "scripts/test_lanes.py", "run", "ml-ere"]

# Vertex AI pipeline steps (services/ere/vertexpipeline): the ere image plus the
# stdlib-only step package, run as `python -m ere_pipeline_steps.<step>` from /app.
FROM ere AS ere-pipeline
COPY services/ere/vertexpipeline/ere_pipeline_steps /app/ere_pipeline_steps

FROM runtime AS tests
RUN uv sync --project ml --locked
COPY packages/contracts/schemas packages/contracts/schemas
COPY tests tests
COPY pytest.ini pytest.ini
COPY scripts/test_lanes.py scripts/test_lanes.py
CMD ["python", "scripts/test_lanes.py", "run", "ml"]

# Vertex AI pipeline step tests (services/ere/vertexpipeline/tests): the ere-tests
# image plus the step package, its tests and the reviewed stage 1 evidence they read.
FROM ere-tests AS ere-pipeline-tests
COPY services/ere/vertexpipeline/ere_pipeline_steps services/ere/vertexpipeline/ere_pipeline_steps
COPY services/ere/vertexpipeline/tests services/ere/vertexpipeline/tests
COPY docs/milestones/ms3/evidence/ere-stage1-2026-11-06 docs/milestones/ms3/evidence/ere-stage1-2026-11-06
CMD ["python", "scripts/test_lanes.py", "run", "ere-pipeline"]
