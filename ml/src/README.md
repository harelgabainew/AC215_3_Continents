# ml/src

Owner: Harel. `antagonist_ml` is an installed Python package using the `src/`
layout ([D08](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/decisions/D08-python-package-naming.md)). Import the
package name, never `src`.

The package now contains rule grounding and time resolution, shared catalog,
period and example utilities, and the checkpoint exporter. The selector, verdict
classifier and their training/data/evaluation modules are retired.
See the [module map](../README.md) and
[versioned recovery](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/research/retired-models.md).
Neural inference lives in `services/rag_api`, not in this package.
