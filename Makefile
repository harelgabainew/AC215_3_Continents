# Compatibility entry point. Recipes are maintained once, in justfile.
.DEFAULT_GOAL := help
.PHONY: help run stop build up up-live teardown status logs smoke test test-api test-rag test-ml test-ml-ere test-ere test-ere-pipeline test-e2e test-web-browser lint test-lanes test-infra check-live-compose check-ms4-compose check-web check-all coverage test-training test-training-pipeline train-reranker deploy

help:
	just --list

run:
	just up

stop:
	just teardown

build up up-live teardown status logs smoke test test-api test-rag test-ml test-ml-ere test-ere test-ere-pipeline test-e2e test-web-browser lint test-lanes test-infra check-live-compose check-ms4-compose check-web check-all coverage test-training test-training-pipeline deploy:
	just $@

train-reranker:
	just train-reranker $(TRAIN_ARGS)
