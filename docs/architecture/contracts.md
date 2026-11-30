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

Relationship records add nullable `ere_code` and `ere_message` and an optional
`ere_live` record, alongside `ere_status`. A passed gate can receive a completed,
unsupported, unavailable or error outcome; failed/unresolved gates remain blocked
and unsupported gates remain unsupported. Only passed gates carry service
exchanges. The record's status/code/message must match the assessment, and its fit
must be for the requested target and premise series. `AnalysisResponse`
additionally checks the request against the factual claims using the pure
`ere_mapping.py` authority: jointly asserted premises and one non-predictive
conclusion, each grounded to a single series, with up to three distinct premise
series and a target no premise shares. Metric alternatives and either/or premises
remain unsupported. No diagnostic changes `ClaimResult.verdict` or the factual gate.

Canonical definitions and consumers:

- [Analysis and calculation models](../../packages/contracts/src/antagonist_contracts/models.py)
- [Argument models](../../packages/contracts/src/antagonist_contracts/argument.py)
- [ERE records](../../packages/contracts/src/antagonist_contracts/ere.py)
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

The on-demand ERE fit records in-sample selection; it does not produce forecasts,
causal findings or new factual verdicts. The frozen-report `ere-service-1.0`
envelopes were removed on November 30, 2026. Python can still validate dated
0.9.0 fixtures; the live browser requires 0.10.0.

See the [implemented argument flow](argument-verification-flow.md) and
[ERE application integration record](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md).
Harel and Martin share
application/model changes; Pam owns cloud deployment. This records implementation,
not teammate sign-off or completed MS3 delivery.
