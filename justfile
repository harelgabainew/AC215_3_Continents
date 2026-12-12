# Project command shortcuts. Docker, uv and npm still manage their own work.
# Compose reads the root .env; just does not load or print credentials.
[windows]
set shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# List the available project commands.
default:
    @just --list

# Build the runtime images without starting the application.
build:
    uv run --no-project --python 3.13 python scripts/offline_compose.py build api rag_api ere web

# Start the offline demo, even if .env selects live providers.
up:
    uv run --no-project --python 3.13 python scripts/start_app.py --mode offline

# Start the complete live stack; requires provider credentials and model files.
up-live:
    uv run --no-project --python 3.13 python scripts/start_app.py --mode live

# Stop the selected local stack, preserving named volumes and saved analyses.
teardown mode="offline":
    uv run --no-project --python 3.13 python scripts/start_app.py --mode {{mode}} --action down

# Render and validate the full profile with placeholders, without provider calls.
check-live-compose:
    uv run --no-project python scripts/check_live_compose.py

alias down := teardown

# Show running services and the completed ingestion job.
status mode="offline":
    uv run --no-project --python 3.13 python scripts/start_app.py --mode {{mode}} --action status

# Show the latest 50 log lines from each service.
logs mode="offline":
    uv run --no-project --python 3.13 python scripts/start_app.py --mode {{mode}} --action logs

# Historical recipe aliases; the documented product commands above are canonical.
[private]
alias ms4-up := up
[private]
alias ms4-status := status
[private]
alias ms4-logs := logs
[private]
alias ms4-down := teardown
[private]
alias check-ms4-compose := check-live-compose

# Run the API, contract, grounding and verifier tests in Docker.
test-api:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm api-tests

# Run the retrieval, ingestion and reranker tests in Docker.
test-rag:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm rag-tests

# Run the model export tests in Docker.
test-ml:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm ml-tests

# Build the frontend; its Dockerfile runs the frontend quality checks.
check-web:
    uv run --no-project --python 3.13 python scripts/offline_compose.py build web

# Run the offline ERE snapshot/predictor-selection tests in Docker.
test-ml-ere:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm ml-ere-tests

# Run the ERE report service tests in Docker.
test-ere:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm ere-tests

# Run the ERE Vertex AI pipeline step tests in Docker.
test-ere-pipeline:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm ere-pipeline-tests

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
check-all: lint test-lanes check-live-compose test test-infra

# Check offline fixtures by default; `just smoke live` opts into provider calls.
smoke mode="offline":
    uv run --no-project --python 3.13 python scripts/start_app.py --mode {{mode}} --action smoke

# Browser workflows plus the isolated browser-to-API/ERE integration stack.
test-e2e:
    uv run --no-project --python 3.13 python scripts/test_e2e.py

# Dispatch the existing gated deployment of remote main; never pushes local code.
deploy:
    gh workflow run deploy-gke-apps.yml --ref main -f smoke=true

# Offline test suite for the original frozen training recipe.
test-training:
    docker build --target tests -f experiments/harel/semantic-grounding-2026-10/Dockerfile -t antagonist-training-tests .
    docker run --rm --network none antagonist-training-tests

# Offline tests for the active Vertex training and publication pipeline.
test-training-pipeline:
    docker build --target tests -f experiments/pam/reranker-vertex-ai/Dockerfile -t antagonist-vertex-training-tests .
    docker run --rm --network none antagonist-vertex-training-tests

# Train the original frozen recipe locally; outputs remain outside Git.
train-reranker *args:
    uv run --no-project python -c "from pathlib import Path; Path('artifacts/training-runs').mkdir(parents=True, exist_ok=True)"
    docker build --target runtime -f experiments/harel/semantic-grounding-2026-10/Dockerfile -t antagonist-reranker-training .
    docker run --rm --mount "type=bind,source={{justfile_directory()}}/artifacts/training-runs,target=/outputs" --mount type=volume,source=antagonist-training-hf-cache,target=/cache/huggingface antagonist-reranker-training --output /outputs/reranker-training {{args}}

[private]
alias test-web-browser := test-e2e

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
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage api-tests python scripts/run_backend_coverage.py api

coverage-rag:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage rag-tests python scripts/run_backend_coverage.py rag

coverage-ere:
    uv run --no-project --python 3.13 python scripts/offline_compose.py run --build --rm -e SOURCE_REVISION -v ./artifacts/backend-coverage:/app/artifacts/backend-coverage ere-tests python scripts/run_backend_coverage.py ere

coverage: coverage-api coverage-rag coverage-ere
    uv run --project services/api --locked python scripts/combine_backend_coverage.py artifacts/backend-coverage --floor 70
