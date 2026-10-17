.PHONY: run stop test smoke train train-verdict test-web-browser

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

train:
	docker compose --profile training run --build --rm train

train-verdict:
	docker compose --profile training run --build --rm train-verdict
