# Narrow follow-up after the first V3 result

**Prepared after `results/paired-01`, before V3b provider outputs.** This is a
post-result development iteration. It uses the same known frozen examples and
does not create an independent acceptance result. The original adapter, runner,
tests and failed V3 comparison remain unchanged.

## Observed failure and new hypothesis

The broad source-review stage regressed exact span recovery from 79/83 for the
fresh V2 comparator to 69/83. It sometimes replaced a complete clause with one
word, selected `unused` boundaries for substantive content, or classified a slot
as metadata while also selecting a substantive source interval. The new context
gate also reduced comment stance matching from 76/80 to 74/80.

V3b removes those two new mechanisms. It starts from V2 and makes a narrower
change: clarify complete first-person boundaries in the existing span question;
retain a valid initial span when another slot is duplicated/invalid; and use
proposition-stance choices that describe content rather than the speaker's
endorsement. There is no additional review call, no automatic subject insertion,
no new context override and no case-specific label or regex correction.

Exact duplicate source intervals are retained once. Other invalid/overlapping
slots remain recorded and make the source partial. Selection audit preserves
the relationship between the initial slots and final scoped claim IDs. Attribution
questions apply only to the final retained spans. Questions, comments and plain
metadata still create no claims when the model selects a zero count.

## Comparison and decision

Run fresh V2 and V3b on the same 20 discussions. Use the unchanged evaluator and
alternate execution order by case index. Retain all errors/abstentions, preserve
all labels, and report the original, V2 contrast and new targeted groups separately.
The unchanged larger experimental budget ceilings remain available to both arms,
but each now uses at most three calls per source.

Use the original continuation criterion: combined exact-span recovery and
attribution must not decline, unmatched spans must not increase, and comment and
proposition stance must not decline against this fresh V2 comparator. Inspect
individual regressions and known failure families as well. A favorable result
selects a development candidate only; remaining context failures must be reported.

Do not present this as an isolated causal ablation: the narrower candidate changes
span wording, slot decoding and proposition-stance wording together. It diagnoses
the failed broad review approach, but does not quantify each change independently.
The earlier failed result stays visible alongside the follow-up.

All code, datasets, tests, run evidence and reports stay in this V3 experiment
folder. No production code, previous experiment source, or project guide changes
are authorized by this follow-up.
