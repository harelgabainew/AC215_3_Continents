# Contracts and interfaces

The implemented single-claim analysis contract is **v0.8.0**. Its optional
`ClaimSpec.verification_check` represents reviewed comparisons, thresholds,
changes, derived metrics and alternative readings. The deterministic verifier
checks every required observation; alternative readings must agree before a
factual verdict. Decimal observations and calculations travel as strings.

Contract 0.7.0 previously removed `verdict_model` and added candidate reranking
provenance. `AnalysisResponse.model_version` identifies an applied reranker;
it is not the identity of a learned truth predictor. Operational failures are
HTTP errors, separate from claim verdicts.

Canonical definitions and consumers:

- [Python models](../../packages/contracts/src/antagonist_contracts/models.py)
- [Generated transport types](../../apps/web/api/generated/analysis_response.ts)
- [Runtime validation](../../apps/web/api/contracts.ts)
- [Regeneration and test instructions](../../packages/contracts/README.md)

The browser currently requires exactly one claim and schema 0.8.0. Update models,
exports, generated schemas/types, runtime guards and producer/consumer tests
together. See [interfaces](current-technical-architecture.md#7-interfaces-and-response-structure)
and [outcome meanings](claim-verification-flow.md#6-verdicts-abstentions-and-failures).

The [MS3 contract proposal](../milestones/ms3/PLAN_ms3_v2.md#6-contracts-and-api-integration)
adds separate argument/ERE schemas while preserving the single-claim contract.
Those types and endpoints are not implemented. Harel coordinated the MS2
contracts; Harel and Martin share proposed MS3 application/model work, with
Pam owning cloud deployment. This is not a record of teammate sign-off.
