FROM python:3.13-slim AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv
COPY packages/contracts/pyproject.toml packages/contracts/pyproject.toml
COPY packages/contracts/src packages/contracts/src
COPY ml/pyproject.toml ml/uv.lock ml/
COPY ml/src ml/src
COPY configs configs
COPY services/ere/pyproject.toml services/ere/uv.lock services/ere/
COPY services/ere/src services/ere/src
RUN uv sync --project services/ere --locked --no-dev --extra live
ENV PATH="/app/.venv/bin:$PATH" ERE_ARTIFACT_DIR=/app/ere-bundle
USER 10001:10001
EXPOSE 8003
CMD ["python", "-m", "uvicorn", "antagonist_ere.main:app", "--host", "0.0.0.0", "--port", "8003", "--no-access-log"]

FROM runtime AS tests
USER root
RUN uv sync --project services/ere --locked --extra live
COPY packages/contracts/schemas packages/contracts/schemas
COPY tests tests
COPY services/api/src services/api/src
COPY pytest.ini pytest.ini
COPY scripts/smoke_ere.py scripts/smoke_ere.py
COPY scripts/run_backend_coverage.py scripts/run_backend_coverage.py
ENV PYTHONPATH=/app/services/api/src
CMD ["python", "-m", "pytest", "-q", "tests/ere", "tests/ml/test_ere_artifacts.py", "tests/contracts/test_ere_contracts.py", "tests/unit/test_ere_client.py"]

# Cloud Run image with the frozen bundle baked in (services/ere/pulumi). Build only
# with the named context: --build-context ere-bundle=<bundle directory>.
FROM runtime AS cloudrun
USER root
COPY --from=ere-bundle . /app/ere-bundle
RUN chmod -R a+rX,go-w /app/ere-bundle
USER 10001:10001
