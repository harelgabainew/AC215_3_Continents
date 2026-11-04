# Jev interpretation, construction and eligibility — November 4, 2026

**The three layers are now measured separately. Adding more operational context
did not improve the experiment overall.** The new prompt improves catalog
coverage but regresses on natural wording and comparison roles. Keep the
diagnostic separation; do not promote the richer prompt or change production.

This is an isolated follow-up to [v3](../jev-grounding-v3-2026-11-04/README.md).
No FRED observation request, numerical truth calculation, integration or push was
performed. These experiments still concern one claim, not multi-claim argument
decomposition.

## What was changed

The new workflow is:

1. **Interpretation:** retain every model selection, selected probability,
   source date, quantity, scale and unit before confidence or eligibility gates.
2. **Construction:** assemble the selected meaning with the production
   `VerificationMetric`, `VerificationCheck` and `ClaimSpec` contracts. Missing
   selections, unsupported scope and construction exceptions have different
   statuses. A valid typed object is not evidence of a correct interpretation.
3. **Eligibility:** separately record production validation, calendar, future-date,
   confidence, entity-definition, explicit-ID and source-unit issues. Retain the
   interpretation even when execution is rejected.

[layers.py](layers.py) imports the existing `make_check`, `period`, `shift`,
`observation_day`, `required_observations`, `resolve_period` and `observation_date`
helpers. It does not run the regex grounder to supply or repair Jev's prediction.
The compiler fills display dates when the existing calendar helper permits it;
otherwise the selected periods remain in `verification_check.periods`, with
nullable display dates and a separate calendar issue. Such a schema is not ready
for execution merely because it passes Pydantic validation.

The richer prompt now receives:

- The actual exported `ClaimSpec` and `VerificationCheck` JSON schemas.
- Legal operators extracted from the existing observation-check implementation.
- Direction aliases from the existing grounder.
- Reviewed metric readings from `configs/metric_phrases.json`, filtered only by
  the supplied metadata candidates, including transformation/magnitude rules.
- Short explanations of existing operation meanings and precision conventions.

See [operational-reference.json](operational-reference.json) and
[operations.py](operations.py). The schemas and operator sets are generated from
code. The explanatory prose is an adapter interpretation of that code, not a
machine-generated formal specification. Precision mapping and model-choice
assembly still contain adapter logic. We did not refactor production to centralize
the two existing precision paths.

Jev still answers typed Choice questions; it is not directly generating arbitrary
`ClaimSpec` JSON. Its second actual API call receives the first call's selected
values. The native schema is assembled locally. Neither labels nor baseline
predictions enter either request.

## New live evaluation

All requests, labels, source hashes and the 0.65 policy threshold were frozen
before the first new provider result. There were 1,290 cases and 2,580 API calls.

The second column below measures exact canonical meaning of the **proposed
interpretation before eligibility**, over supported reference cases only. It
includes model selection plus deterministic assembly; it is not an isolated
measurement of model intelligence. Unresolved/unscorable cases remain in that
denominator. The last columns also credit correct abstentions on unsupported
references, so their denominators differ.

| Cohort | Correct proposed meaning before eligibility | Final exact after eligibility | Previous v3 final | Current grounder final |
| --- | ---: | ---: | ---: | ---: |
| Golden | 150/163 | 128/174 | 140/174 | 173/174 |
| Development paraphrases | 25/30 | 29/40 | 34/40 | 22/40 |
| Previous reserved paraphrases, now regression | 25/30 | 30/40 | 34/40 | 20/40 |
| Catalog templates | 992/1,000 | 984/1,000 | 978/1,000 | 995/1,000 |
| Previous fresh24, now regression | 14/16 | 20/24 | 23/24 | 10/24 |
| New boundary probes | 6/7 | 10/12 | Not run | 5/12 |

Across the new runs, 1,255 typed schemas were constructed, with **zero construction
exceptions**. The other 35 cases had unsupported scope or unresolved selections.
This does not imply 1,255 correct meanings: six incorrect supported interpretations
survived eligibility (four golden, one development, one regression40). None of the
44 designated unsupported cases was accepted. Those counts are limited to these
tests and are not a general safety guarantee.

### What the layer separation explains

On golden174, the new prompt produced 150 correct supported interpretations.
Eligibility rejected **33 of those correct interpretations**. Ten other supported
cases had a wrong canonical meaning, and three were unresolved/unscorable.
There were 40 confidence-rejected constructed proposals in total, including both
correct and incorrect meanings. Removing the threshold would therefore not be a
demonstrated fix.

The largest prompt regression is comparison-role selection. Under the same new
compiler, the old responses had two weak `comparison_target` selections on
golden174; the richer prompt had 30. Weak first-metric selections decreased from
12 to seven. More application knowledge helped some metric decisions while
damaging role selection. A plausible explanation is confusion between source
mention order and the schema's baseline/target or left/right order; this is an
inference from the outputs, not a proven causal mechanism. The combined prompt
change was not a repeated randomized ablation.

For example, the new model correctly identifies both Treasury series in
`the 10-year Treasury yield exceeded the 2-year Treasury yield`, but selects the
wrong comparison target. That is a semantic interpretation error, despite correct
series/date extraction and a valid output schema. Confidence rejects that example.

### Controlled boundary probes

The 12 new probes have **53 predeclared source/entity/scope fields**. All 53 were
correct: scope 12/12, first metric 11/11, source-date lists 11/11, quantity 11/11,
unit 6/6, second metric 1/1 and scale 1/1. These annotations deliberately do not
cover every operation or operand-role field. Complete meaning was 6/7 on supported
probes; one cross-series direction was wrong. Do not advertise 53/53 as perfect
argument understanding.

The probes demonstrate the requested division of responsibility:

- A 2037 unemployment comparison retains the requested dates and schema; the
  historical-execution layer rejects its future dates.
- Non-first-of-month daily dates remain visible for a monthly series; calendar
  eligibility rejects them without replacing them with nearby observations.
- A CPI percentage-point claim retains the stated amount and unit; compatibility
  rules reject execution instead of silently rewriting the claim into percent.
- Both `exactly 4.20%` and `exactly 104.20%` unemployment assertions are interpreted
  as written. Neither is fact-checked in this workflow.
- A signed currency amount retains sign and decimal precision.
- Monthly wording for quarterly federal debt preserves the literal month and
  reports the unresolved calendar policy, rather than silently changing it to Q4.

## Replaying the previous responses isolates adapter effects

No new calls were made for this table. The actual frozen v3 answers were decoded
and assembled through the new layers; the model did not get another chance.

| Cohort | Correct proposed meaning before eligibility | Final exact with new layers |
| --- | ---: | ---: |
| Golden | 152/163 | 144/174 |
| Development | 26/30 | 34/40 |
| Regression40 | 26/30 | 34/40 |
| Catalog | 987/1,000 | 978/1,000 |
| Previous fresh24 | 15/16 | 23/24 |

The replay's 144/174 is an **offline adapter result**, not a new Jev score replacing
the preserved 140/174 v3 result. The new compiler records confidence only for fields
used by the selected operation, separates definition/eligibility checks, and uses
shared constructors. Thus replay is not a pure reporting-only transformation.

This replay also corrects an earlier diagnosis: several old inflation cases
reported a final definition-validation failure, but their first-stage metric
selection was already `none`. The definition step then returned `unresolved`.
Those failures cannot be attributed solely to an overly strict second-stage gate.
The new report exposes both stages so the earliest failure remains visible.

## Remaining policy and measurement limitations

- Legacy absolute-change claims use exact amounts in some paths; compositional
  plain amounts use rounding intervals. The new compiler preserves the explicit
  compositional policy and reports disagreements against the unchanged legacy
  references. It does not guess the old parser's route to inflate its score.
- Candidate coverage and candidate-generation rules still constrain Jev. Whole
  date and amount selection reuse the frozen v3 source-candidate code.
- The schemas contain optional fields and permit some combinations rejected by
  execution rules. Schema validity, completeness for execution, semantic accuracy
  and factual truth are four different properties.
- Catalog queries are one explicit-ID template per series. They are not a natural
  language benchmark across 1,000 series. Five catalog reference dates are beyond
  the fixed 2026-10-18 cutoff; the original positive labels were preserved.
- Calendar-reference conventions are not fully consistent: old `fresh-09`
  expects Q4 from `By December`, while new `boundary-11` expects execution
  abstention for a literal December period on a quarterly series. Both keep the
  extracted month visible. These different reference assumptions need review;
  neither label was changed after prediction, and the cohorts are reported
  separately rather than treating that policy question as solved.
- Old retrieval exports are replayed. New probes use controlled candidate pools
  from actual indexed metadata, not new live semantic retrieval. No RAG quality
  improvement is claimed.
- All old sets are regression/development evidence. Boundary12 is agent-authored,
  not independently human-reviewed. No policies were tuned after its outcomes.
- Eligibility checks metadata and configured rules only; availability of actual
  FRED observations and numerical verdicts remain untested here.

## Validation and evidence

- **12 offline tests passed** in [test_layers.py](test_layers.py), including
  preservation of future dates, incompatible units, low-confidence selections,
  reversed comparison order, cross-series roles, and implausible assertions.
- **Zero provider errors**, zero decoding/evaluation errors and zero construction
  exceptions in the new runs.
- The freeze, original v3 sources, imported production sources, old archives,
  two-call handoffs and merged response shapes are verified by [report.py](report.py).
- [Results summary](results/summary.json) contains counts and latency by run.
- [Evidence archive](results/evidence.zip) contains exact prompts, provider
  responses, raw interpretations, typed schemas, eligibility reasons, scores,
  frozen labels and source. [Manifest](results/evidence-manifest.json) records
  member and archive hashes. `.env` and credentials are excluded.

The new calls consumed **20,460,705 input tokens**, estimated **$0.859** using the
previously recorded $0.042/million input price and free-output assumption. This is
not an invoice. Golden median/p95 latency was approximately **556/674 ms** for both
sequential calls together, excluding retrieval and evaluation. Catalog used four
workers; other cohorts used two. Offline replays made zero provider calls.

## Reproduce

Use the same repository checkout and the sibling v2/v3 experiment files. These
scripts deliberately import frozen v3 helpers rather than silently modifying or
copying a new version of the prior experiment. Extract the evidence archive into
this directory to restore ignored `inputs/` and `runs/`. Original input bytes are
preserved so freeze hashes can still be checked.

```bash
# No model or FRED calls:
uv run --project ml --locked python -m pytest experiments/harel/jev-grounding-v4-2026-11-04/test_layers.py -q

# In a clean experiment copy with no runs/golden directory, new paid Jev calls:
uv run --project experiments/harel/jev-grounding-v2-2026-11-04 --locked python \
  experiments/harel/jev-grounding-v4-2026-11-04/live.py --cohort golden --workers 2

# Score recorded responses; requires a previously unused evaluation.json path:
uv run --project ml --locked python \
  experiments/harel/jev-grounding-v4-2026-11-04/evaluate.py --cohort golden
```

On this machine use `uv.exe` and `--link-mode copy`. Do not rerun `prepare.py` over
the frozen inputs. Evaluation directories are immutable. The report packager can
rebuild summaries/archives but cannot change predictions or frozen inputs.

## Decision

Keep the three-layer diagnostics. Reject the richer prompt as an overall
replacement for v3. The next focused experiment should resolve comparison roles
without mixing source order and schema operand order, while retaining the shared
operation definitions. Evaluate that separately from series selection and calendar
eligibility. Do not lower thresholds or revise labels to make this run look better.
