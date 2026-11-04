# Analysis API source

Import `antagonist_api`, never `src`
([D08](../../../docs/decisions/D08-python-package-naming.md)). The API uv project
uses `package = false`; Docker and the documented local development command
expose `services/api/src` through `PYTHONPATH`. The API project is not installed
as a distribution by `uv sync`.

| Implemented location under `antagonist_api/` | Responsibility |
|---|---|
| `main.py` | FastAPI application, active routes and dependency-error handling |
| `orchestration/analysis_pipeline.py` | Retrieval, shared ML grounding, observation acquisition and verification |
| `retrieval.py` | RAG HTTP adapter and candidate compatibility checks |
| `observations.py` | Bounded FRED requests and observation validation |
| `verification/quantitative_verifier.py`, `verification/compositional_verifier.py` | Reviewed deterministic calculations and evidence/eligibility checks |
| `catalog.py`, `errors.py`, `logger.py` | Shared configuration access, failure types and structured request logging |

`routes/`, `models/`, `config.py` and `dependencies.py` are inactive scaffolds.
The discussion and multimodal modules are placeholders, as are the smaller
future helper files under `verification/`. They must not be counted as working
features merely because their paths exist.

See the [API guide](../README.md) for current endpoints and commands. Harel and
Martin share non-cloud MS3 implementation; Pam owns cloud deployment. The
[MS3 plan](../../../docs/milestones/ms3/PLAN_ms3_v2.md) maps proposed discussion
and ERE extensions onto this existing implementation.
