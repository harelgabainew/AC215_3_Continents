# Discussion verification

The browser submits an attributed post and ordered comments. The API persists the job before returning its ID. As each stage completes, the user can inspect the evidence already available.

## Source ownership and classification

The supplied author labels identify contributions within this discussion. They do not authenticate a real-world identity. Jev classifies stance, relevance and mentions. A speaker's position and the factual accuracy of a statement are independent. Weak classifications remain unclear. An inflammatory tone alone cannot decide whether an embedded, independently measurable fact is correct.

An attributed factual result needs a confident self-assertion tied to the original source span. Other results remain unbound. The [shared verifier](argument-verification-flow.md) checks eligible statements and records their receipts. Unresolved anecdotes, opinions, questions and opposing claims remain represented.

## How the cases are constructed

| Stage | Reads | Produces |
| --- | --- | --- |
| Classify and verify | One supplied contribution and target | Stance, uncertainty, attribution and individual checks |
| Assemble | Checkpoints across all sources | Evidence registry, coverage and unresolved checks |
| Support | Original registry and role instructions | Cited supporting case, including limitations |
| Oppose | Same registry and opposing role instructions | Cited objections and counterevidence |
| Arbiter | Registry and both completed cases | Synthesis of agreements, disagreements and gaps |

The worker runs these stages sequentially. Both sides see the full registry. For mixed speakers only confidently assigned points enter a side. The arbiter cannot change facts. Validation checks source coverage, citations, wrong-source attribution and selected numerical or status inconsistencies. Accepted text still requires semantic evaluation. See [the role implementation](../../services/agents/README.md).

## Contracts and bounds

`discussion-2.0` with `evidence_first: true` enables the [recovery workflow](discussion-preparation-flow.md). Older requests retain their corresponding contract. Nested factual results use their own analysis schema. Reply references must point to an earlier source. The API enforces owner, concurrency, daily and provider limits before committing more paid work.

```mermaid
sequenceDiagram
  participant UI as Discussion Live UI
  participant API as Job API
  participant Store as SQLite / configured Firestore
  participant Dispatch as Local dispatcher / configured Cloud Tasks
  participant Worker as Stage worker
  participant Engine as Jev + factual pipeline + optional ERE
  participant Vertex as Vertex report roles
  UI->>API: Submit attributed post/comments and idempotency key
  API->>API: Authenticate owner and check admission/budgets
  API->>Store: Persist immutable input and dispatch intent
  API-->>UI: Job identity and initial status
  Dispatch->>Store: Claim pending dispatch
  Dispatch->>Worker: Schedule work (cloud path uses private OIDC)
  Worker->>Store: Acquire lease and reserve stage budget
  loop Each supplied source
    Worker->>Engine: Classify and verify eligible text
    Engine-->>Worker: Facts, uncertainty and eligible ERE context
    Worker->>Store: Checkpoint source results
  end
  Worker->>Worker: Assemble all-source evidence registry
  loop Support, oppose, then arbiter
    Worker->>Vertex: Role instructions and source-qualified evidence
    Vertex-->>Worker: Structured candidate report
    Worker->>Worker: Validate schema, coverage and citations
    Worker->>Store: Persist accepted output or explicit failure
  end
  UI->>API: Poll job / request cancellation
  API->>Store: Owner-scoped read or cancellation update
  Store-->>API: Stages, results and terminal/partial status
  API-->>UI: Render facts and available reports with limitations
```

The sequence groups repeated task dispatches. When recovery is available the user can continue with existing evidence or request one round before reports. A cancellation, stale lease or changed fingerprint prevents a late stage from overwriting the saved state. If a provider call has uncertain usage, the job retains its reservation.

## Files and operation

- [Job repository, dispatcher and worker](../../services/api/src/antagonist_api/jobs/README.md)
- [Stage engine and role generation](../../services/api/src/antagonist_api/discussion/)
- [Admission, flags and provider limits](../../services/api/README.md)
- [Evaluation overlay](../../compose.discussion-evaluation.yaml) and [browser operations](../../apps/web/README.md)
- [Historical implementation and validation](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/architecture/discussion-verification-flow.md)

A partial job can still contain useful evidence. Inspect source coverage, role statuses and reason codes before concluding why a report is missing.
