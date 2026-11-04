# ml/src

`antagonist_ml` is an installed Python package using the `src/`
layout ([D08](../../docs/decisions/D08-python-package-naming.md)). Import the
package name, never `src`.

The package now contains rule grounding and time resolution, shared catalog,
period and example utilities, and the checkpoint exporter. The selector, verdict
classifier and their training/data/evaluation modules are retired.
See the [module map](../README.md) and
[versioned recovery](../../docs/research/retired-models.md).
Current neural inference lives in `services/rag_api`, not in this package.

Harel and Martin share upcoming non-cloud implementation. The
[MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md) describes proposed ERE
extensions; they are not part of this package yet.
