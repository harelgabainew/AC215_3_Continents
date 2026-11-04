# Jev grounding follow-up — hypotheses before new model runs

November 4, 2026. Isolated work under Harel; the application and the first
experiment's source, labels and measured outputs remain unchanged.

## H1: the original rejection questions lost valid meanings

Separate task kind, explicit amount presence, unit meaning and specific unsupported
assertions. A relative percent is a calculation, not a requirement that the source
series be measured in percent. Equality without a numerical amount must not ask
the model to infer a zero quantity. Test the revised questions first on the reused
30 regression cases and 30 paraphrases with their original fixed-three context.
This is prompt development; improved scores here are not held-out evidence.

## H2: Jev can read date parts and select literal spans

Compare regex candidate discovery with typed model choices for year/month/day/
quarter/relative anchor and token-boundary selection for amount and unit spans.
Code should perform calendar arithmetic and exact decimal normalization, preserve
source evidence and reject unresolved or invalid values. This does not require an
additional generative model provider: only Jev is configured locally. More capable
extraction is a hypothesis to measure, not an assumption about model precision.

## H3: retrieval can replace the fixed three-series options

Use the existing Chroma index, frozen EmbeddingGemma encoder and trained MiniLM
reranker against all 1,000 metadata records. Record actual returned candidates,
protected exact/alias matches, reranker status and model/index identities. Compare
top-k candidate recall independently of grounding quality. Preserve raw retrieval
and the application's parser-assisted exact-ID additions as distinct contexts.
The extractor cannot recover a correct series absent from its candidate list.

## H4: a measured hybrid may preserve existing capabilities

Compare Jev alone with a clearly labeled existing-grounder-first fallback design.
Retain richer ClaimSpec/VerificationCheck semantics and existing abstentions;
do not call a hybrid score a Jev-only score. Assess unsafe new acceptances as well
as extra correct answers. No candidate, proposal or routing rule may use expected
answers or case IDs. Do not silently discard original baseline mistakes.

## Evaluation boundaries

- Keep old fixed-three diagnostics separate: broad catalog context can change
  whether a case such as California unemployment is resolvable.
- Evaluate all 174 original golden interpretation cases with full operations,
  alternatives, transformations, periods and quantity/rounding semantics. The
  factual labels are not extraction labels; NO_CONCLUSION can still be correctly
  grounded. The golden set is reused development evidence.
- Existing 3,000 explicit-ID examples cover 1,000 catalog entries. Report these
  as generated catalog compatibility checks, not natural-language generalization.
- Create 80 new synthetic challenges, 40 development and 40 reserved for the
  final frozen candidate. Freeze them before model runs, split by wording family,
  and retain source/provenance. They are agent-authored, not human-independent.
- Report cohorts separately, including per-kind/frequency/unit results,
  candidate recall, exact semantics, safe abstentions, false acceptances,
  provider errors, latency, token usage and estimated cost. Never exclude failed
  requests from accuracy denominators.
- The practical success condition is no loss on baseline-correct cases and no
  extra unsupported acceptances, plus additional correct interpretations. A
  pooled score dominated by generated templates does not establish this.

## Sources

- [TypeSafe date extraction](https://docs.typesafe.ai/cookbooks/date_extraction_cookbook)
- [TypeSafe pre-parsed extraction](https://docs.typesafe.ai/cookbooks/pre_parsed_value_extraction_cookbook)
- [Current application flow](../../../docs/architecture/claim-verification-flow.md)
- [First experiment](../jev-grounding-2026-11-04/README.md)

Individual runs must save immutable protocol/source/request hashes before API
calls. Any changes after viewing development results become a new run. The reserved
set is evaluated only after selection; later changes require a new independent set.

## Post-run deviation: challenge split

The intended wording-family split above was not achieved as a separation of
linguistic templates. The frozen 40-development / 40-reserved split separates
authored claim families (series, dates and assertions), while reusing sentence
patterns across the two sets. The same agent authored both sets. The reserved
set was evaluated after the final policy freeze, but it is not template-independent
or independently human-authored evidence. Preserve this limitation when reporting
the reserved result; do not retroactively relabel the original hypothesis as met.
See [the final evaluation](EVALUATION.md) for the recorded outcomes.
