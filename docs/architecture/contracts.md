# Contracts and interfaces

The current analysis contract is **v0.7.0**. See
[Interfaces and response structure](current-technical-architecture.md#7-interfaces-and-response-structure)
for endpoints and fields, and
[Verdicts, abstentions and failures](claim-verification-flow.md#6-verdicts-abstentions-and-failures)
for their user-facing meanings.

The deterministic `verdict` is authoritative; `verdict_model` is removed.
Candidate `reranking` provenance is separate from the original retrieval score. Decimal values are transmitted as strings. Operational failures are
HTTP errors, not claim verdicts.

Canonical definitions: [Python models](../../packages/contracts/src/antagonist_contracts/models.py),
[generated transport types](../../apps/web/api/generated/analysis_response.ts) and [runtime validation](../../apps/web/api/contracts.ts), and
[contract package instructions](../../packages/contracts/README.md).
Coordinator: Harel.
