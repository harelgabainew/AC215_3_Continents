# Source preservation and stance: two measured V3 approaches

**Local experiment with real hosted Jev 1.14.0, November 19, 2026.** The narrow
V3b follow-up meets the predeclared development-continuation criteria: exact spans,
attribution and proposition stance improve; unmatched predictions decrease; comment
stance does not decline. It remains experimental, with no production promotion.

All changes, code, data, tests, evidence and reports from this task are confined
to this folder. V1/V2 source and evidence are preserved. No RAG/FRED/ERE request,
case generation, arbiter, frontend change, training or deployment was performed.

## Dataset and comparison boundaries

The evaluation comprises the unchanged original six discussions, eight V2
contrast threads and six new V3 targeted threads: **20 roots, 80 comments and
83 expected proposition mentions**. The new six were frozen before any V3
provider call, after automated consistency review. No human adjudication or
independent holdout is claimed. The same evaluator and labels apply to both arms
of each paired run; order alternates by case index.

V3b was designed after seeing V3's failure and uses these already observed
development cases. It is not a fresh acceptance test or a controlled measurement
of each individual prompt/compiler change. Earlier results and labels remain
unchanged. No unfavorable cases were omitted or selectively rerun.

## First approach: additional review and context override failed

The original V3 added a source-review call before attribution and a structured
context decision that could override stance to `unclear`.

| First paired run | Fresh V2 | V3 |
|---|---:|---:|
| Exact expected spans recovered | 79/83 | **69/83** |
| Extra/unmatched predictions | 5 | 5 |
| Comment stance | 76/80 | 74/80 |
| Model calls | 247 | 312 |
| Reported input + output tokens | 598,130 | 909,920 |

The reviewer repaired three subject omissions but introduced thirteen new exact-
span misses. All fourteen expected mentions missing from final V3 output had
appeared completely in an initial selected span. The review shortened them to a
single word, selected unusable boundaries, or classified substantive content as
metadata. Its five unmatched predictions were three `prices` fragments and two
`UNRATE` fragments, not invented words. Eight quoted mentions lost exact matches.

For example, DISC2-001/c3 initially selected the complete quote; review reduced
it to `UNRATE`. DISC-002/c2's substantive numerical counterclaim was labeled
metadata despite correctly selected source boundaries. No provider or structural
error explains these semantic regressions.

The context override improved two comment stances but damaged four. It changed
neutral policy preferences to `unclear`, and changed DISC3-004/c3's supporting
reply to `unclear` even though its event/place references were supplied. A useful
context mechanism must distinguish genuine missing information from resolvable
references and general statements. This version did not do that reliably.

The first design therefore fails its continuation rule and is retained only as
negative experimental evidence in [paired-01](results/paired-01/comparison.json).

## Narrower follow-up: preserve initial spans and isolate proposition stance

V3b starts from V2's three stages. It clarifies complete first-person boundaries,
handles proposed slots independently, collapses exact duplicate intervals with
an explicit audit, and gives proposition stance its own content-based options.
It removes the extra review and context override entirely.

| Follow-up, identical 20 discussions | Fresh V2 | V3b |
|---|---:|---:|
| Expected spans recovered exactly | 79/83 | **83/83** |
| Correct attributed source, all expected mentions | 79/83 | **83/83** |
| Correct endorsement, all expected mentions | 79/83 | **83/83** |
| Missing expected spans | 4 | **0** |
| Extra/unmatched predictions | 5 | **3** |
| Proposition stance | 75/83 | **79/83** |
| Comment stance | 76/80 | 76/80 |
| Relevance | 76/80 | 76/80 |
| Exact content-type set | 68/80 | 66/80 |
| Inflammatory Boolean | 80/80 | 80/80 |

This is full exact-span recall on this small authored set, not perfect extraction:
V3b emits 86 mentions, three of which are not expected substantive content.
All 100 classification request objects are identical between V2 and V3b; the
observed content-label difference arises despite identical submitted questions
and input. It remains in the report and demonstrates that repeated provider
answers cannot be assumed identical. No stability or significance claim is made.

| Group | Exact spans: V2 → V3b | Proposition stance: V2 → V3b | Comment stance: V2 → V3b |
|---|---:|---:|---:|
| Original six threads | 22/23 → 23/23 | 21/23 → 21/23 | 22/24 → 22/24 |
| V2 contrast eight threads | 30/32 → 32/32 | 28/32 → 31/32 | 31/32 → 31/32 |
| New targeted six threads | 27/28 → 28/28 | 26/28 → 27/28 | 23/24 → 23/24 |

## Concrete fixes and remaining errors

- **Complete subjects:** the previously truncated first-person preference spans
  now match their source, including `I` and `We`. The model selects the full
  boundaries; the compiler never inserts an omitted subject.
- **Genuine reason retained:** DISC2-003/c4's substantive clause after an
  interaction wrapper is retained instead of losing all claims when proposed
  slots collide. Duplicate/invalid slots and count mismatches remain visible.
- **Quotation content versus speaker attitude:** the withheld supporting-quote
  cases retain their content stance independently of reported endorsement and
  a neutral commenter. Attribution and endorsement match all expected mentions.
- **Resolvable references retained:** the supplied-context reply in DISC3-004/c3
  keeps its correct stance; there is no unconditional context override.

Three extra non-domain statements remain:

| Source | Extra emitted text |
|---|---|
| DISC-004/c2 | `Stop insulting people` |
| DISC2-006/c2 | `I have no position on the main post` |
| DISC3-006/c2 | `I have not taken a position on the post` |

The four remaining proposition-stance mismatches are the legacy reported forecast
in DISC-004/c4 and missing-context denials in DISC-005/c3, DISC2-002/c4 and
DISC3-004/c1. The missing-context comments still select `refutes` under a rubric
expecting conservative `unclear`. The legacy forecast/withholding annotation has
a known neutral-versus-unclear ambiguity. These policies need human review; their
labels were not changed to improve the scores.

DISC2-002/c4 and DISC3-004/c1 are marked complete despite the missing-context
stance mismatch. Partial-status handling therefore does not establish safe
abstention for these inputs; source validity and a completion flag are insufficient
grounds for treating their stance as settled.

V3b does **not** solve missing-context interpretation. It improves source
preservation and quote-content separation while retaining that limitation.
Initial zero counts or undercounts can still omit content; this trial does not
establish robustness to longer inputs or real social-media discussions.

## Uncertainty, execution and tests

| Follow-up observation | V2 | V3b |
|---|---:|---:|
| Source items available | 100/100 | 100/100 |
| Partial source items | 55 | 57 |
| Complete sources matching every scored field | 42/100 | 37/100 |
| Discussions matching all selected fields | 4/20 | 6/20 |
| Complete discussions matching all scored fields | 0/20 | 1/20 |
| Model calls | 248 | 249 |
| Reported input/output tokens | 524,884 / 75,852 | 535,874 / 75,834 |
| Median discussion latency | 2.9545 s | 2.9595 s |
| Provider/structural-error receipts | 0/0 | 0/0 |

Selected-label success includes tentative decisions. More complete source text
does not eliminate low-confidence boundaries, count disagreements or remaining
classification errors. The 0.65 convention remains uncalibrated. The follow-up
uses about 1.8% more reported tokens; its single-run timing does not establish a
speed difference or production capacity.

The initial design's 49 offline tests and V3b's 46 tests pass together: **95
checks** using scripted responses. They test decoder consistency, typed offsets,
slot isolation, context behavior, budgets, paired denominators, baseline isolation
and output-path restrictions. They do not substitute for the measured model run.

## Evidence and decision

The original [protocol](PROTOCOL.md), [first comparison](results/paired-01/comparison.json),
[follow-up protocol](FOLLOWUP_PROTOCOL.md), [follow-up comparison](results/followup-01/comparison.json),
[per-source V3b scores](results/followup-01/v3b/scores.json) and
[combined validation receipt](validation-followup.json) preserve the rationale
and evidence. Both runs have source/lock snapshots, raw structured requests and
responses, per-stage timings, per-source receipts and hash manifests.

Keep **V3b as the preferred source-preservation candidate in the experiment**.
Do not promote the failed broad review/context approach. Before production use,
review the remaining metadata/stance policy with a human and test independently
reviewed discussion examples. Any later factual-engine experiment must preserve
these uncertainty and source-ownership boundaries.
