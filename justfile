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

# Build and start the application, then wait for healthy services.
up:
    docker compose up --build -d --wait --wait-timeout 600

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

# Run the three backend test suites and the frontend build checks.
test: test-api test-rag test-ml check-web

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
    npm --prefix services/api/pulumi test
    npm --prefix services/rag_api/pulumi ci --ignore-scripts --no-audit --no-fund
    npm --prefix services/rag_api/pulumi test

# Backend coverage is collected per locked component and combined by CI.
coverage-api:
    docker compose --profile test run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage api-tests python scripts/run_backend_coverage.py api

coverage-rag:
    docker compose --profile test run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage rag-tests python scripts/run_backend_coverage.py rag

coverage-ere:
    docker compose --profile test run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage ere-tests python scripts/run_backend_coverage.py ere

coverage: coverage-api coverage-rag coverage-ere
    uv run --project services/api --locked python scripts/combine_backend_coverage.py artifacts/backend-coverage --floor 50
