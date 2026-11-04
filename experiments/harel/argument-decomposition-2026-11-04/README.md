# Jev argument decomposition — November 4, 2026

The isolated experiment now extracts multiple statements and the reasoning links
asserted between them. On the new 50-example argument golden set, the frozen raw
pipeline matched the complete reference graph on **33/49 within-limit cases
(67.3%)**. The remaining example deliberately exceeds the six-statement limit and
was correctly returned as overflow. This is a useful regression baseline, but
does not meet the proposed 90% graph-extraction gate or justify production integration.

The [original design](PLAN.md), [frozen source identities](freeze.json),
[JSON schema](schema.json), [machine-readable results](results/summary.json),
[full evidence archive](results/evidence.zip) and
[archive manifest](results/evidence-manifest.json) preserve the experiment.
The [single-claim baseline](../SINGLE_CLAIM_BASELINE.md) and production are unchanged.

## New golden set

[Argument golden set v1](../../../golden_dataset/arguments/README.md) contains
50 agent-authored examples: five each for independent claims, inference, explicit
causation, joint premises, chains, conditionals, negation/contrast, shared context,
disjunction, and limits/Unicode. [Read all examples](../../../golden_dataset/arguments/CASES.md).

There are 125 annotated statement mentions; 118 belong to the 49 within-limit
cases and seven to the overflow example. There are 41 reference links. Labels
describe the speaker's meaning, not whether economic assertions are true.
The data and runtime were authored together, then frozen before provider outcomes.
This is **not an independently reviewed or held-out benchmark**. Human review of
ambiguous scope and inference-kind annotations is still needed. Keep v1 immutable;
make any reviewed label revision a separate version, with reasons.

## What actually runs

1. Preserve the stripped original text and enumerate source tokens with exact
   half-open Unicode code-point offsets. Jev chooses the statement count, including
   hypothetical and alternative statements; more than six becomes overflow.
2. In another API call, Jev chooses each statement's start and end tokens.
   Python copies that exact substring and rejects overlapping or invalid spans.
3. Given the extracted statements, Jev chooses assertion scope, statement type,
   negation and date/subject context references, plus a disjunction group and a
   coverage assessment. Missing context stays a reference; no query is fabricated.
4. One API call per candidate conclusion selects its premise group and relation
   (unspecified inference, causal, predictive, conditional, contrast or denied
   causation), and an explicit source connective where available.
5. Python assembles and validates the [argument schema](schema.json). Links retain
   `assessment_status: not_assessed` and `matched_rule_id: null`. Two true numerical
   statements do not establish that their connecting inference is valid.
6. A separate offline diagnostic hands eligible historical statements to the
   **unchanged production grounder**, preserving native `ClaimSpec` outputs and
   abstentions. Hypothetical/alternative statements are skipped; shared references
   require resolution. No FRED histories or factual verdicts are requested.

Jev's System One API uses schema-constrained choices, rather than arbitrary free
JSON generation. All prompt instructions and choices are in [extractor.py](extractor.py);
the archive records every actual request and response. The provider received raw
text and runtime choices in the primary run, never expected labels.
See the official [System One API](https://docs.typesafe.ai/api/system-one) and
[Choice primitive](https://docs.typesafe.ai/primitives/choice).

The representation is inspired by the separation of premises, conclusions and
inference rules in [Modgil and Prakken's ASPIC+ tutorial](https://journals.sagepub.com/doi/10.1080/19462166.2013.869766).
It does not implement ASPIC+ attack, defeat, preferences or acceptability semantics,
or certify causal relationships. Logical assessment remains later work.

## Measured results

Both modes used `jev-1.14.0`, `typesafe-sdk==0.7.5`, two workers per mode, zero
retries, and the same frozen data. Raw and diagnostic runs were executed concurrently.

| Metric | Raw text, end to end | Correct spans supplied, diagnostic only |
| --- | ---: | ---: |
| Valid schema / attempted examples | 50/50 | 50/50 |
| Complete graph exact / within-limit cases | 33/49 | 43/49 |
| Spans + links + disjunction exact | 36/49 | 46/49 |
| Exact statement spans | 99/118 | 118/118 supplied |
| Link precision | 35/40 (87.5%) | 38/40 (95.0%) |
| Link recall | 35/41 (85.4%) | 38/41 (92.7%) |
| Negation flags correct on aligned spans | 95/99 | 114/118 |
| API/provider errors | 0 | 0 |
| Actual API calls | 266 | 167 |
| Median / p95 argument latency | 1,318 / 1,876 ms | 769 / 1,247 ms |

The oracle diagnostic supplies **only statement IDs, source text and offsets**;
it does not supply scope, negation or relation answers. It isolates downstream
extraction from segmentation and is not an end-to-end score. Its overflow is
determined by supplied spans, not model detection. Latencies exclude retrieval,
grounding and FRED; modes perform different numbers of calls.

Strict scoring first matches exact source boundaries, then compares directed
premise sets, grouping, relation, inference kind, polarity and disjunction.
Complete-graph success additionally requires all five statement attributes.
Connective spans are validated for source fidelity but are not required to match
the reference connective exactly by this primary metric. This is a bounded graph
metric, not proof of every field's semantic correctness.
Scope, statement type and both context fields matched on all aligned spans
(99 raw, 118 diagnostic); the full reference denominator remains 118.

All 50 examples remain accounted for: 49 ordinary graphs and one explicit overflow
test. All ordinary predictions retain `partial` status because semantic coverage
is not certified. Uncovered source spans and low-confidence choices remain visible.

## Failure analysis

- Nineteen raw statement spans differ across ten examples. Eighteen differences
  involve edge punctuation or quotes. The remaining one moves a leading date out
  of the statement into retained argument context (ARG-003); it is not silently lost.
- A **post-hoc punctuation-trimming diagnostic**, with no new model calls or changed
  labels, raises complete graphs to 42/49 and spans to 117/118. This is not the frozen
  primary score or a validated fix; [boundary_sensitivity.py](boundary_sensitivity.py)
  records exactly what changed. Future tuning should use new evaluation examples.
- ARG-010: unspecified inference instead of the reference predictive kind.
  ARG-023: causal instead of unspecified inference for “Consequently.”
- ARG-042: missing inference from disjunctive premises.
- ARG-031, ARG-034 and ARG-045: four wrong negation flags, although the original
  source words remain intact. These matter before any downstream verification.

Some reference interpretations deserve human review, particularly denied causal
phrases and distinguishing predictive from unspecified inference. Reported scores
use the original labels; none were changed to agree with provider answers.

## Handoff to the existing schema

| Offline statement outcome | Raw spans | Supplied spans | Reference statements/attributes |
| --- | ---: | ---: | ---: |
| Grounded native ClaimSpec | 34 | 35 | 35 |
| Grounder abstained | 55 | 55 | 55 |
| Context resolution needed | 6 | 5 | 5 |
| Future/non-historical type skipped | 1 | 1 | 1 |
| Hypothetical/alternative scope skipped | 22 | 22 | 22 |
| Total statements | 118 | 118 | 118 |

This diagnostic supplies all 1,000 indexed metadata candidates as a controlled
pool. It is **not live RAG/reranking coverage**, a Jev per-statement extraction
evaluation, or evidence of FRED execution. Grounder abstentions remain failures to
produce executable requests, distinct from graph extraction. Shared date/subject
references still need a resolver. Current negation errors also prevent treating
these diagnostic handoffs as safe production inputs.

Actual saved examples include [therefore](results/example-ARG-006.json),
[joint premises](results/example-ARG-016.json) and
[a conditional](results/example-ARG-026.json). Each includes the original text,
actual model graph and actual offline grounder outcome, including abstentions.

## Boundaries and next decision

The experiment supports at most six statements, twelve schema links, 240 enumerated
source tokens and 8,000 characters. The current extractor selects one incoming
premise group per conclusion and one disjunction group per argument. Multiple
independent reasons for one conclusion, multiple OR groups, unfamiliar connectives
and more complex scope remain unresolved; the schema's link capacity is not proof
of extractor coverage. A finite connective lexicon identifies marker candidates.
Confidence below 0.65 creates a diagnostic uncertainty, not a fabricated answer
or automatic removal. Over-limit text stays visible; invalid assembly is an error.

Before promotion: review the labels, separately fix boundary handling, negation,
relation typing and OR premises, then retest on fresh cases. Decide context
resolution and per-statement grounding independently. No further tuning or
application integration is included in this run.

## Reproduction and evidence

From the repo root, using `uv` (`uv.exe` in this WSL environment):

```bash
uv run --project experiments/harel/jev-grounding-v2-2026-11-04 --locked python -m pytest experiments/harel/argument-decomposition-2026-11-04/test_experiment.py -q
```

The 12 offline tests passed. They cover golden structure, source fidelity, invalid
graphs, choice bounds, raw-prompt separation, scoring sensitivity and overflow.
These are structural checks; semantic accuracy comes from the live run above.

`run.py --mode raw --workers 2` and `run.py --mode oracle --workers 2` use the same
locked environment and the local `JEV_API_KEY` from the root `.env`. To inspect the saved run, extract the archived `runs/` files. To make new paid
calls, use a separate experimental copy with no existing `runs/raw` or `runs/oracle`
directory; runners refuse existing mode directories. Do not overwrite the frozen evidence. Scoring uses
`evaluate.py --mode raw` / `--mode oracle`; those outputs also refuse overwrite.
`handoff.py --mode raw|oracle|reference` uses `uv run --project ml --locked python`
and the prior v2 catalog artifact. `package_results.py` validates frozen identities
and packages results; it makes no model calls. Never regenerate v1 while evaluating.

There were **433 live calls**, **1,225,242 input tokens**, and **220,176 output
tokens**. At the experiment's recorded assumption of $0.042 per million input
tokens and free output, estimated cost is **$0.05146**, not a billing statement.
The ZIP retains exact requests, responses, scored cases, handoffs, frozen sources,
golden labels and dependency lock. Its manifest hashes every member; packaging
scans for the actual local API key without storing it. Ignored `runs/` duplicates
are unnecessary once the archive is retained. No commit or push was performed.
