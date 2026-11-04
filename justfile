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
