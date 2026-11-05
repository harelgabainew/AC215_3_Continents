# Contracts and interfaces

The live analysis contract is **0.10.0**. `input_type: single_claim` means one
person’s submission, with zero-to-six extracted statements. `AnalysisResponse`
contains the original text, source-linked `argument`, one `execution` per statement,
zero or more independently owned `claim_results`, and relationship factual gates.
A skipped or unresolved statement has an execution record, not a fabricated verdict.

`ClaimSpec.verification_check` retains the reviewed calculation representation.
Decimal observations and calculations travel as strings. Required evidence,
source spans, statement/result IDs and relationship references are validated in
Python and in the browser. A factual gate cannot turn supported facts into proof
of a causal or predictive relationship: assessment remains `not_assessed`, even
when optional ERE statistical context completes.

Relationship records add nullable `ere_code`, `ere_message`, `ere_request` and
`ere_response`, alongside `ere_status`. A passed gate can receive a completed,
unsupported, unavailable or error outcome; failed/unresolved gates remain blocked
and unsupported gates remain unsupported. Only passed gates carry service
exchanges. Paired envelopes must agree on IDs/profile, status/code/message and
metrics; the result's fitted sample must contain the full claim window.
`AnalysisResponse` additionally checks the request against the factual claims
using the pure `ere_mapping.py` authority. The initial profile supports explicit
adjacent-month CPIAUCSL percentage changes as predictor and UNRATE level comparisons
as target. Year-over-year inflation, metric alternatives and multi-premise links
remain unsupported. No diagnostic changes `ClaimResult.verdict` or the factual gate.

Canonical definitions and consumers:

- [Analysis and calculation models](../../packages/contracts/src/antagonist_contracts/models.py)
- [Argument models](../../packages/contracts/src/antagonist_contracts/argument.py)
- [ERE service envelopes](../../packages/contracts/src/antagonist_contracts/ere.py)
- [Factual-check to ERE mapping](../../packages/contracts/src/antagonist_contracts/ere_mapping.py)
- [Generated transport types](../../apps/web/api/generated/analysis_response.ts)
- [Runtime validation](../../apps/web/api/contracts.ts)
- [Regeneration and test instructions](../../packages/contracts/README.md)

Deploy API and frontend together. Update models, exported schemas, generated
TypeScript, runtime guards and producer/consumer tests together. Older MS2 fixtures
remain historical regression inputs, never a live API fallback.
`AnalysisResponse.model_version` identifies an applied reranker, while Jev model,
prompt and compiler provenance are recorded separately. Neither is a learned
truth predictor. Provider errors remain distinct from factual outcomes; one
statement’s failure need not discard another statement’s verified evidence.

The internal ERE endpoint retains its own `ere-service-1.0` contract. Its frozen
report records in-sample selection, provenance and limitations; it does not
produce forecasts, causal findings or new factual verdicts. Python can still
validate dated 0.9.0 fixtures; the live browser requires 0.10.0.

See the [implemented argument flow](argument-verification-flow.md) and
[ERE application integration record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).
Harel and Martin share
application/model changes; Pam owns cloud deployment. This records implementation,
not teammate sign-off or completed MS3 delivery.
