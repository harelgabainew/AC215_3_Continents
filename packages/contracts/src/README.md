# Python contract package

Import `antagonist_contracts` from the installed component environment. The [package layout decision](../../../docs/decisions/D08-python-package-naming.md) explains the `src/` structure.

| Boundary | Source |
| --- | --- |
| Analysis request, evidence and result | [models.py](antagonist_contracts/models.py) and [argument.py](antagonist_contracts/argument.py) |
| Claim session, answers and assessment | [preparation.py](antagonist_contracts/preparation.py) and [assessment.py](antagonist_contracts/assessment.py) |
| Discussion, roles and source review | [discussion.py](antagonist_contracts/discussion.py), [cases.py](antagonist_contracts/cases.py) and [discussion_preparation.py](antagonist_contracts/discussion_preparation.py) |
| Statistical context | [ere.py](antagonist_contracts/ere.py), [ere_model.py](antagonist_contracts/ere_model.py) and the [model mapping](antagonist_contracts/ere_model_mapping.py) |

The [public package](antagonist_contracts/__init__.py) and focused import modules preserve existing import paths. `provenance.py` and `snapshot_manifest.py` contain planning comments only. Use the [contract workflow](../README.md) for changes to models, schemas, client types or runtime checks.
