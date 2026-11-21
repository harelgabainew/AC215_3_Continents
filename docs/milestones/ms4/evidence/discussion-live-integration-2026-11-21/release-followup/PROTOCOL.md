# Discussion Live release follow-up

November 21, 2026. Written before this follow-up's paid calls. The user requested
the existing application design, a runnable input example, and completion of the
remaining validation and release in the existing shared Google Cloud project.
This does not imply a new project, a new infrastructure owner or teammate review.

## Fixed local development batch

`cases.json` contains the new input-only UI example and unchanged requests from
the four representative earlier jobs. Only `input` enters the API; expectations,
prior results and review notes stay outside production. These are known authored
development cases, not held-out accuracy or independent human acceptance data.
Preserve every attempt separately. No automatic retry of a failed generation.

Run the actual container frontend/Nginx, API, durable worker, Jev, populated RAG
with the approved active reranker, live FRED, eligible frozen ERE and Vertex
`gemini-3.8-flash`. Capture exact submitted input, response, stage receipts,
configuration/source/image identities, generated text/citations, usage and UI.
The final UI example must be submitted through its Load example affordance.

Acceptance review is separate from product generation. A second agent inspects
the final saved outputs against these criteria; no claim of human acceptance is
made by that review:

1. Every source and the full target survive, with exact ownership and visible
   uncertainty. All three roles must complete structurally for the selected
   demonstrator; `partial` must remain visible when source interpretation warrants it.
2. Supported, refuted and unresolved claims retain their own engine statuses.
   No source inherits another source's dates, observations or verification.
3. Each narrative's citations support its factual statements. Source-local
   assessments stay local; global comparisons cite every compared check/source.
4. Opinions, criteria, conditional positions, anecdotes and reactions are represented
   according to their scope, not mislabeled as failed quantitative verification.
5. The supporting/opposing cases acknowledge contrary facts, and the arbiter
   considers the complete record without forced balance or a fabricated winner.
6. No new numerical evidence or unsupported causal/forecast finding is introduced.
   ERE remains a separate frozen in-sample diagnostic, including predictor removal.
7. No known material attribution/citation/status defect may be dismissed because
   schema validation passed. A failed attempt requires a specific fix and separate
   new evidence; preserve the failure in the reported denominator.

## Bounded continuation

Reuse the original evaluation job database and the single US$5 Vertex ledger.
At the start, the saved job admission ledger records 12 jobs, 30 generation calls,
1,197,691 input tokens, 184,955 output tokens, 439 Jev calls and 18 FRED requests.
The accounted Vertex amount is US$0.454416; unknown attempts remain reserved.

The user's newly requested validation batch permits five additional jobs. Any
evaluation-only daily extension must record the date, reason, previous usage and
finite ceiling without changing counters or production defaults. For this batch:
17 total daily jobs, 45 generation calls, 2,447,691 input tokens and 348,795 output
tokens; existing Jev/FRED caps and per-job limits remain. The US$5 total is unchanged.
Do not create a fresh database or reset quotas to evade the existing ledger.
Further attempts require a deliberate recorded decision within the remaining cap.
Jev/infrastructure cost is outside the Vertex-only ledger, as in prior evidence.

## Hosted acceptance

Use the team's existing Pulumi organization/stacks and Google Cloud project.
First inspect an actual preview and preserve current ownership and rollback
identities. Add scoped persistence, queue and private worker resources without
creating replacement state or a second Firebase owner. Staging can keep generation
disabled while the report review runs. Hosted evidence must separately demonstrate
Firebase identity/ownership, task OIDC, persistence, duplicate delivery, recovery,
cancellation, monitoring and rollback. Local SQLite or mocked SDK tests do not
establish those properties. An approved local model artifact does not establish
active cloud reranking until its hosted readiness and request trace are observed.
