# Contract source package

`antagonist_contracts` is an installed Python package with a `src/` layout
([D08](../../../docs/decisions/D08-python-package-naming.md)). Import the package
name, never `src`.

`antagonist_contracts/models.py` is the executable analysis-contract authority
(version `0.10.0`); it incorporates source-linked argument types from
`argument.py`, attached on-demand diagnostic types from `ere.py`, and the pure
claim-to-series mapping in `ere_mapping.py`. A completed diagnostic is context,
not a relationship verdict. `__init__.py` exports the main types, and leaf modules such as `analyze_request.py`,
`claim_spec.py` and `analysis_response.py` provide focused re-exports.
`snapshot_manifest.py` remains a comment-only future scaffold; it is not an
implemented snapshot contract.

Use the [contract update workflow](../README.md) when changing models, JSON
schema exports, generated frontend types or runtime validation.
