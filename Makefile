.PHONY: run stop test smoke train-reranker test-training test-web-browser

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
	docker compose build web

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
