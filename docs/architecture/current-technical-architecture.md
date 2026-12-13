# Technical architecture

[Deployment and sequence diagrams](system-overview.md) · [Implementation map](README.md) · [Operational runbooks](../../infra/runbooks/README.md)

## Cloud deployment

Firebase Hosting serves the browser application. Firebase Authentication handles Google sign-in. The browser sends its ID token to the HTTPS gateway configured in [web Pulumi](../../apps/pulumi/Pulumi.dev.yaml). The gateway directs ordinary requests to FastAPI and routes `/internal/` to a worker that verifies the calling service identity. A browser token cannot authorize a worker task.

The [GKE application stack](../../infra/gke-apps/pulumi/README.md) deploys the API, worker, RAG, Chroma and ERE in the `antagonist` namespace. The API and worker use the same application image with distinct entry points. Cloud Run services supply image and configuration inputs to Pulumi. GKE uses its own job database, queue, scheduler and Chroma volume. Changing the web backend does not migrate stored jobs.

| Boundary | Data and responsibility |
| --- | --- |
| Browser → API | Authenticate the user, validate input and apply configured account and IP limits. Admission checks the shared daily allowance and records the owner. |
| API → Firestore | Persist the request, idempotency state and pending work. Polling and reopening enforce ownership. The browser stores the history index by account and API origin. |
| Cloud Tasks → worker | Carry a job or session reference. The worker checks identity, acquires a lease and records stage results. Provider calls run outside database transactions. |
| Cloud Scheduler → worker | Reconcile work awaiting dispatch. A failed sweep can recover without changing completed job results. |
| Worker → providers | Use Jev for interpretation, RAG for metadata, FRED for observations, ERE for eligible statistical context and Vertex AI for generated reports. |

## How evidence travels

The [Claim session](claim-preparation-flow.md) and each eligible [Discussion source](discussion-verification-flow.md) use the same [argument verifier](argument-verification-flow.md). The verifier records the chosen indicator, observation period, transformation and factual result. A retrieval score describes a candidate’s relevance. The numerical verdict comes from the calculation.

A relationship must pass its factual prerequisites before it can receive model context. The enabled v3 path can fit eligible source-owned predictors against a target over aligned historical observations. The original frozen CPI and unemployment profile remains available for compatibility. An unavailable fit leaves the factual receipt intact. See [ERE profiles](../../services/ere/README.md).

A Claim assessment and the three Discussion roles receive bounded evidence. Source IDs, coverage and unresolved checks travel with that evidence. The API validates returned references and retains incomplete states when a stage fails. A well-formed citation alone does not prove that the generated interpretation is correct.

## Failure boundaries

| Symptom | First check |
| --- | --- |
| The statement has no numerical verdict | Inspect the extracted type, confidence, units, dates and [clarification policy](../engineering/ms4-review-safeguards.md). |
| A report is missing but facts remain | Inspect the saved stage, provider budget, citation validation and reason code. |
| An analysis stops progressing | Compare job state with dispatch, queue age, lease state and worker logs. |
| A public request returns 503 | Match the gateway log to the pod request. A failed backend connection and an application credential failure require different checks. See [GKE triage](../../infra/runbooks/gke-alerts.md). |

## Local execution

`just up` uses the real UI, API, worker and SQLite with recorded provider results for bundled examples. `just up-live` selects providers, a local index and configured credentials. Local live ranking is shadow by default. The hosted profile applies the published reranker. See [startup](../../infra/runbooks/startup.md) and [release automation](../../infra/runbooks/ms5-release-automation.md).

[Historical architecture and deployment observations](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/architecture/current-technical-architecture.md) retain their original dates. [MS5 evidence](../milestones/ms5/README.md) identifies the revision and scope of each verification.
