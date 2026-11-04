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
RAG owns locally loaded reranker inference. ERE model/training modules remain
planned work; Jev is an external model, not a model trained by this project.
