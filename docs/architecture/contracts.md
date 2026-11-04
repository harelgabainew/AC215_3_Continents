# Contracts and interfaces

The live analysis contract is **0.9.0**. `input_type: single_claim` means one
person’s submission, with zero-to-six extracted statements. `AnalysisResponse`
contains the original text, source-linked `argument`, one `execution` per statement,
zero or more independently owned `claim_results`, and relationship factual gates.
A skipped or unresolved statement has an execution record, not a fabricated verdict.

`ClaimSpec.verification_check` retains the reviewed calculation representation.
Decimal observations and calculations travel as strings. Required evidence,
source spans, statement/result IDs and relationship references are validated in
Python and in the browser. A factual gate cannot turn supported facts into proof
of a causal or predictive relationship: assessment remains `not_assessed` until
ERE is implemented.

Canonical definitions and consumers:

- [Analysis and calculation models](../../packages/contracts/src/antagonist_contracts/models.py)
- [Argument models](../../packages/contracts/src/antagonist_contracts/argument.py)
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

See the [implemented argument flow](argument-verification-flow.md). ERE request,
artifact and report contracts remain unfinished MS3 work. Harel and Martin share
application/model changes; Pam owns cloud deployment. This records implementation,
not teammate sign-off or completed MS3 delivery.
