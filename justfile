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

# Start the credential-free offline demo; ANTAGONIST_MODE=live selects the base stack.
up:
    uv run --no-project --python 3.13 python scripts/start_app.py --scope base

# Offline demo by default; ANTAGONIST_MODE=live selects the full MS4 provider stack.
ms4-up:
    uv run --no-project --python 3.13 python scripts/start_app.py

ms4-status:
    uv run --no-project --python 3.13 python scripts/start_app.py --action status

ms4-logs:
    uv run --no-project --python 3.13 python scripts/start_app.py --action logs

# Preserve all named volumes and saved jobs.
ms4-down:
    uv run --no-project --python 3.13 python scripts/start_app.py --action down

# Render and validate the full profile with placeholders, without provider calls.
check-ms4-compose:
    uv run --no-project python scripts/check_ms4_compose.py

# Stop the application, keeping the saved index and model cache.
down:
    uv run --no-project --python 3.13 python scripts/start_app.py --scope base --action down

# Show running services and the completed ingestion job.
status:
    uv run --no-project --python 3.13 python scripts/start_app.py --scope base --action status

# Show the latest 50 log lines from each service.
logs:
    uv run --no-project --python 3.13 python scripts/start_app.py --scope base --action logs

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
    uv run --no-project --python 3.13 python scripts/start_app.py --action smoke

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
