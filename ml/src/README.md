# ml/src

Owner: Harel. `antagonist_ml` is an installed Python package using the `src/`
layout ([D08](../../docs/decisions/D08-python-package-naming.md)). Import the
package name, never `src`.

The package now contains rule grounding and time resolution, shared catalog,
period and example utilities, and the checkpoint exporter. The selector, verdict
classifier and their training/data/evaluation modules are retired.
See the [module map](../README.md) and
[versioned recovery](../../docs/research/retired-models.md).
Neural inference lives in `services/rag_api`, not in this package.
