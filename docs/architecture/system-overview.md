# System overview

The [technical architecture](current-technical-architecture.md) describes the service boundaries. The diagrams show the configured hosted path and the steps that create a result. [Release evidence](../milestones/ms5/README.md) records individual checks.

## Hosted deployment

```mermaid
flowchart TD
    User[Browser] -->|Load web app| Web[Firebase Hosting]
    User -->|Google sign-in| Auth[Firebase Authentication]
    User -->|HTTPS and ID token| Gateway[GKE Gateway]
    Gateway -->|Public API routes| API[FastAPI]
    API --> Store[(Firestore jobs and reports)]
    API --> Queue[Cloud Tasks]
    Queue -->|OIDC task| Gateway
    Scheduler[Cloud Scheduler] -->|OIDC reconciliation| Gateway
    Gateway -->|Internal routes| Worker[Worker checks service identity]
    Worker --> Store
    Worker --> Queue
    Worker --> Pipeline[Shared verifier and report generation]
    API -->|Direct analysis| Pipeline
    Pipeline --> Jev[Jev]
    Pipeline --> RAG[RAG with active reranking]
    RAG --> Chroma[(Chroma metadata)]
    Pipeline --> FRED[FRED observations]
    Pipeline --> ERE[ERE statistical service]
    ERE -->|Model history| FRED
    Pipeline --> Vertex[Gemini on Vertex AI]
    Train[Vertex training and release gate] --> Models[(Published GCS release)]
    Models --> RAG
```

The API, worker, RAG, Chroma and ERE run on GKE. The [Pulumi release](../../infra/runbooks/ms5-release-automation.md) reads service images and configuration from Cloud Run. The browser keeps an account- and API-specific list of saved IDs. The server authorizes every job read.

## Claim and Discussion request flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Web app
    participant API
    participant Store as Firestore
    participant Queue as Cloud Tasks
    participant Worker
    participant Jev
    participant RAG
    participant FRED
    participant ERE
    participant Reports as Vertex AI
    User->>UI: Submit Claim or Discussion
    UI->>API: ID token, request and idempotency key
    API->>API: Check owner, request and limits
    API->>Store: Save input, state and pending work
    API-->>UI: Session or job ID
    API->>Queue: Dispatch work
    Queue->>Worker: Authenticated task via gateway
    loop Claim or each Discussion source
        opt Discussion
            Worker->>Jev: Classify stance, ownership and relevance
        end
        Worker->>Jev: Extract statements and relationships
        loop Each eligible factual statement
            Worker->>RAG: Retrieve indicator metadata
            Worker->>Jev: Resolve typed interpretation
            alt Supported interpretation
                Worker->>FRED: Fetch required observations
                Worker->>Worker: Calculate and record verdict
            else Ambiguous or unsupported
                Worker->>Worker: Record unresolved result
            end
        end
        opt Passed factual gate and eligible relationship
            Worker->>ERE: Request statistical context
            ERE-->>Worker: Fit or explicit limitation
        end
        Worker->>Store: Save completed evidence
    end
    UI->>API: Poll owner-scoped state
    API-->>UI: Evidence and open questions
    opt One recovery round
        UI->>API: Submit clarification
        API->>Queue: Schedule eligible recovery
        Queue->>Worker: Resume from saved evidence
    end
    opt Enabled and requested report stages
        Worker->>Reports: Claim assessment or Discussion cases and arbiter
        Reports-->>Worker: Candidate reports
        Worker->>Store: Save validated results or reasons for failure
    end
    UI->>API: Reopen or poll
    API->>Store: Read authorized result
    API-->>UI: Available reports, facts and limitations
```

The sequence groups the separate stage dispatches. Users can cancel active work. The worker preserves completed factual receipts if an optional model or report fails. See [job execution](../../services/api/src/antagonist_api/jobs/README.md) for leases, dispatch recovery and budgets.

## Local execution

`just up` uses SQLite, local workers and recorded examples. `just up-live` selects the provider-backed Compose stack. The [MS4 design](../milestones/ms4/application-design/README.md) preserves the earlier Cloud Run deployment.
