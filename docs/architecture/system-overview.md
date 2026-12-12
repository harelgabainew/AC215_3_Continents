# System overview

Current code and checked-in deployment topology, December 12, 2026. This page
describes the application; it is not a new cloud availability or model-quality
measurement. Detailed and historical records remain in the
[technical architecture](current-technical-architecture.md).

## Hosted deployment

```mermaid
flowchart TD
    User[Browser] --> Web[Firebase Hosting: React UI]
    User --> Auth[Firebase Google sign-in]
    Web -->|Bearer token and HTTPS| Gateway[GKE HTTPS gateway]
    Gateway --> API[FastAPI: identity, limits, job admission]
    API --> Store[(Firestore: owner-scoped jobs and reports)]
    API --> Queue[Cloud Tasks]
    Queue --> Worker[Private discussion worker]
    Worker --> Store
    API --> Pipeline[Shared argument and preparation pipeline]
    Worker --> Pipeline
    Pipeline --> Jev[Jev: extraction and typed interpretation]
    Pipeline --> RAG[RAG: retrieval and active reranking]
    RAG --> Chroma[(Chroma metadata index)]
    Pipeline --> FRED[FRED observations]
    Pipeline --> ERE[ERE statistical context after factual gates]
    Pipeline --> Vertex[Vertex Gemini: evidence-grounded reports]
    Train[Vertex training and release gate] --> Models[(GCS model release)]
    Models --> RAG
    CI[GitHub CI and Pulumi release] --> Gateway
    CloudRun[Cloud Run image and configuration source] --> CI
```

API, worker, RAG, ERE and Chroma run in GKE. Cloud Run services remain the image
and configuration source for the release workflow. See
[release automation](../../infra/runbooks/ms5-release-automation.md) and
[monitoring](../../infra/runbooks/gke-alerts.md). Authentication, rate limits and
owner checks are enforced by the API; cloud history payloads live in Firestore.

## Claim and Discussion request flow

```mermaid
sequenceDiagram
    actor User
    participant UI
    participant API as API / durable worker
    participant Jev
    participant RAG
    participant Verify as Deterministic verifier
    participant FRED
    participant ERE
    participant Reports as Vertex report generator
    participant Store as Job store
    User->>UI: Submit Claim or Discussion
    UI->>API: Authenticated request and idempotency key
    API->>API: Validate ownership, limits and input
    API->>Store: Persist source text and job state
    loop Each source contribution
        API->>Jev: Extract source-owned statements and interpretation
        loop Each eligible factual subclaim
            API->>RAG: Retrieve indicator metadata candidates
            API->>Jev: Resolve typed fields with bounded evidence
            alt Supported interpretation and sufficient confidence
                API->>Verify: Typed calculation and series selection
                Verify->>FRED: Fetch dated observations
                FRED-->>Verify: Source observations
                Verify-->>API: Verdict and calculation receipt
                opt Passed factual gates and eligible statistical request
                    API->>ERE: Source-owned quantities and model request
                    ERE-->>API: Statistical context or explicit unavailability
                end
            else Ambiguous or unsupported interpretation
                API->>API: Preserve unresolved or abstained result
            end
        end
    end
    API-->>UI: Facts, progress and unresolved items
    opt User supplies optional clarification
        UI->>API: One recovery round
        API->>API: Preserve completed facts and resolve eligible gaps
    end
    API->>Reports: Bounded evidence for assessment or Support, Oppose and Arbiter
    Reports-->>API: Cited reports or recorded generation failure
    API->>Store: Persist results and terminal state
    UI->>API: Poll or reload owner-scoped job
    API-->>UI: Saved evidence, reports and limitations
```

Normative or out-of-scope statements do not become numerical facts merely because
they are submitted. Retrieval rank is not a truth probability. ERE provides
in-sample statistical context, not causal evidence. Report failure or ERE failure
does not reverse completed deterministic checks. Partial and abstained outcomes
remain visible. Exact routing and recovery semantics are in
[argument verification](argument-verification-flow.md) and
[Discussion verification](discussion-verification-flow.md).

## Local modes and diagram history

`just up` selects the internal-network fixture API and actual UI, with SQLite
history and bundled receipts. It performs no live Jev, FRED, RAG-model or Vertex
calls. `just up-live` selects the complete provider-backed Compose profile.
Both use named volumes; `just teardown` preserves them.

The [MS4 application design](../milestones/ms4/application-design/README.md)
includes the submitted architecture, data flow and runtime sequence. Those
diagrams retain their original Cloud Run topology and date; this GKE overview is
the current entry point. Historical diagram content is not silently rewritten.
