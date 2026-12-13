# Interface map

Use the [shared contract guide](../../packages/contracts/README.md) for versioning, generation and compatibility. Python models and exported schemas take precedence over diagrams.

| Boundary | Data crossing it | Owner |
| --- | --- | --- |
| Browser → API | Analysis request, session or Discussion input, idempotency and revision | [API routes](../../services/api/README.md) |
| Interpretation → verification | Statement IDs, source spans, typed measures and time windows | [Shared executor](argument-verification-flow.md) |
| Verifier → browser | Observation receipts, factual outcomes and relationship gates | [Analysis models](../../packages/contracts/src/antagonist_contracts/models.py) |
| Job store → worker | Stored request, checkpoint, lease and budget state | [Job repository](../../services/api/src/antagonist_api/jobs/README.md) |
| Factual gate → ERE | Eligible historical target and source-bound predictors | [Statistical profiles](../../services/ere/README.md) |
| Reports → browser | Cases, citations, source coverage and unresolved issues | [Discussion validation](discussion-verification-flow.md) |

Each boundary can fail separately. Preserve successful evidence when a downstream provider or optional report is unavailable. Runtime guards check both the outer request version and the nested analysis shape.
