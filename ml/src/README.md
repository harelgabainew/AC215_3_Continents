# ml/src

`antagonist_ml` is an installed Python package using the `src/` layout
([D08](../../docs/decisions/D08-python-package-naming.md)). Import the package name,
never `src`.

The package contains promoted Jev argument prompts/extraction, source context,
per-claim questions and typed compilation, shared catalog/calendar/example
utilities, and the checkpoint exporter. The backend owns the actual Jev HTTP
client. Numerical truth remains the API verifier’s responsibility. The old regex
grounder and composition parser were removed from production; historical copies
live only in `tests/reference/`.

See the [module map](../README.md) and [current argument flow](../../docs/architecture/argument-verification-flow.md).
RAG owns locally loaded reranker inference. `antagonist_ml.ere` now contains
immutable history acquisition, monthly features, predictor selection, the offline
runner and the lightweight artifact validator used by the ERE report service.
Held-out evaluation and forecasting remain planned. Jev is an external model,
not a model trained by this project. See [Martin's review handoff](../../docs/milestones/ms3/ERE_MARTIN_REVIEW.md).
