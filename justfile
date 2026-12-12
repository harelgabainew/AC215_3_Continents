# Project command shortcuts. Docker, uv and npm still manage their own work.
# Compose reads the root .env; just does not load or print credentials.
[windows]
set shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# List the available project commands.
default:
    @just --list

# Build the runtime images without starting the application.
build:
    docker compose build

# Start the scoped legacy/base stack (no durable workers); use ms4-up for MS4.
up:
    docker compose up --build -d --wait --wait-timeout 600

# Full MS4 application: matching API/workers, ERE v3 and shadow reranking.
# One-time prerequisites: .env keys/project/model/ADC and released model files.
ms4-up:
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml -f compose.preparation.yaml -f compose.preparation.vertex.yaml -f compose.ms4.yaml --profile discussion --profile preparation --profile ere up --build -d --wait --wait-timeout 600 api web discussion_worker ere
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml -f compose.preparation.yaml -f compose.preparation.vertex.yaml -f compose.ms4.yaml --profile discussion --profile preparation --profile ere up --build -d --no-deps claim_preparation_worker
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml -f compose.preparation.yaml -f compose.preparation.vertex.yaml -f compose.ms4.yaml --profile discussion --profile preparation --profile ere exec -T claim_preparation_worker python -c "from pathlib import Path; assert b'antagonist_api.preparation.runtime' in Path('/proc/1/cmdline').read_bytes(); print('Claim polling process is running (no heartbeat healthcheck).')"

ms4-status:
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml -f compose.preparation.yaml -f compose.preparation.vertex.yaml -f compose.ms4.yaml --profile discussion --profile preparation --profile ere ps -a

ms4-logs:
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml -f compose.preparation.yaml -f compose.preparation.vertex.yaml -f compose.ms4.yaml --profile discussion --profile preparation --profile ere logs --tail 50

# Preserve all named volumes and saved jobs.
ms4-down:
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml -f compose.preparation.yaml -f compose.preparation.vertex.yaml -f compose.ms4.yaml --profile discussion --profile preparation --profile ere down

# Render and validate the full profile with placeholders, without provider calls.
check-ms4-compose:
    uv run --no-project python scripts/check_ms4_compose.py

# Stop the application, keeping the saved index and model cache.
down:
    docker compose down

# Show running services and the completed ingestion job.
status:
    docker compose ps -a

# Show the latest 50 log lines from each service.
logs:
    docker compose logs --tail 50

# Run the API, contract, grounding and verifier tests in Docker.
test-api:
    docker compose --profile test run --build --rm api-tests

# Run the retrieval, ingestion and reranker tests in Docker.
test-rag:
    docker compose --profile test run --build --rm rag-tests

# Run the model export tests in Docker.
test-ml:
    docker compose --profile test run --build --rm ml-tests

# Build the frontend; its Dockerfile runs the frontend quality checks.
check-web:
    docker compose build web

# Run the offline ERE snapshot/predictor-selection tests in Docker.
test-ml-ere:
    docker compose --profile test run --build --rm ml-ere-tests

# Run the ERE report service tests in Docker.
test-ere:
    docker compose --profile test run --build --rm ere-tests

# Run the ERE Vertex AI pipeline step tests in Docker.
test-ere-pipeline:
    docker compose --profile test run --build --rm ere-pipeline-tests

# Lanes are defined once in scripts/test_lanes.py.
# Run every offline backend test lane and the frontend build checks.
test: test-api test-rag test-ml test-ml-ere test-ere test-ere-pipeline check-web

# Lint Python with the ruff version pinned in CI (rules in ruff.toml).
lint:
    uvx ruff@0.17.6 check .

# Fail unless every test file belongs to exactly one test lane.
test-lanes:
    uv run --no-project python scripts/test_lanes.py check

# Everything CI runs offline: lint, lane check, backend/frontend tests, Pulumi tests.
check-all: lint test-lanes check-ms4-compose test test-infra

# Check the running application against real Jev/RAG/FRED argument analysis; requires uv.
smoke:
    uv run --project services/api --locked python scripts/smoke_test.py

# Opt-in durable local Discussion. Stores jobs in a named SQLite volume.
discussion-up:
    docker compose -f compose.yaml -f compose.discussion.yaml --profile discussion --profile ere up --build -d --wait --wait-timeout 600

# Explicit opt-in Vertex credential mount. Set project/model and budget first.
discussion-vertex-up:
    docker compose -f compose.yaml -f compose.discussion.yaml -f compose.vertex.yaml --profile discussion --profile ere up --build -d --wait --wait-timeout 600

# Stops Discussion and the local application while preserving every data volume.
discussion-down:
    docker compose -f compose.yaml -f compose.discussion.yaml --profile discussion --profile ere down

discussion-status:
    docker compose -f compose.yaml -f compose.discussion.yaml --profile discussion --profile ere ps -a

discussion-logs:
    docker compose -f compose.yaml -f compose.discussion.yaml --profile discussion --profile ere logs --tail 80 api discussion_worker

# Configuration/resource-graph tests use Pulumi mocks and never contact GCP.
test-infra:
    npm --prefix services/api/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix services/api/pulumi run --if-present test
    npm --prefix services/rag_api/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix services/rag_api/pulumi run --if-present test
    npm --prefix services/data/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix services/data/pulumi run --if-present test
    npm --prefix services/auth/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix services/auth/pulumi run --if-present test
    npm --prefix services/ere/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix services/ere/pulumi run --if-present test
    npm --prefix apps/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix apps/pulumi run --if-present test
    npm --prefix infra/ci/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix infra/ci/pulumi run --if-present test
    npm --prefix infra/gke/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix infra/gke/pulumi run --if-present test
    npm --prefix infra/gke-apps/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix infra/gke-apps/pulumi run --if-present test
    npm --prefix experiments/pam/reranker-vertex-ai/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix experiments/pam/reranker-vertex-ai/pulumi run --if-present test

# Backend coverage is collected per locked component and combined by CI.
coverage-api:
    docker compose --profile test run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage api-tests python scripts/run_backend_coverage.py api

coverage-rag:
    docker compose --profile test run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage rag-tests python scripts/run_backend_coverage.py rag

coverage-ere:
    docker compose --profile test run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage ere-tests python scripts/run_backend_coverage.py ere

coverage: coverage-api coverage-rag coverage-ere
    uv run --project services/api --locked python scripts/combine_backend_coverage.py artifacts/backend-coverage --floor 70
