.PHONY: run stop test smoke train-reranker test-training test-web-browser lint test-lanes test-infra check-ms4-compose check-all

TRAIN_ARGS ?=
TRAIN_DOCKERFILE = experiments/harel/semantic-grounding-2026-10/Dockerfile

run:
	docker compose up --build -d

stop:
	docker compose down

test:
	docker compose --profile test run --build --rm api-tests
	docker compose --profile test run --build --rm rag-tests
	docker compose --profile test run --build --rm ml-tests
	docker compose --profile test run --build --rm ml-ere-tests
	docker compose --profile test run --build --rm ere-tests
	docker compose --profile test run --build --rm ere-pipeline-tests
	docker compose build web

lint:
	uvx ruff@0.17.6 check .

test-lanes:
	uv run --no-project python scripts/test_lanes.py check

PULUMI_DIRS = services/api/pulumi services/rag_api/pulumi services/data/pulumi services/auth/pulumi services/ere/pulumi apps/pulumi infra/ci/pulumi infra/gke/pulumi infra/gke-apps/pulumi experiments/pam/reranker-vertex-ai/pulumi

test-infra:
	set -e; for dir in $(PULUMI_DIRS); do \
		npm --prefix "$$dir" ci --ignore-scripts --no-audit --no-fund; \
		npm --prefix "$$dir" run --if-present test; \
	done

check-ms4-compose:
	uv run --no-project python scripts/check_ms4_compose.py

check-all: lint test-lanes check-ms4-compose test test-infra

test-web-browser:
	docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-browser-tests .
	docker run --rm --init --ipc=host antagonist-browser-tests

smoke:
	python scripts/smoke_test.py
	uv run --project services/api --locked python scripts/smoke_calculations.py

train-reranker:
	docker build --target runtime -f $(TRAIN_DOCKERFILE) -t antagonist-reranker-training .
	mkdir -p "$(CURDIR)/artifacts/training-runs"
	docker run --rm --mount "type=bind,source=$(CURDIR)/artifacts/training-runs,target=/outputs" --mount type=volume,source=antagonist-training-hf-cache,target=/cache/huggingface antagonist-reranker-training --output /outputs/reranker-training $(TRAIN_ARGS)

test-training:
	docker build --target tests -f $(TRAIN_DOCKERFILE) -t antagonist-training-tests .
	docker run --rm --network none antagonist-training-tests
