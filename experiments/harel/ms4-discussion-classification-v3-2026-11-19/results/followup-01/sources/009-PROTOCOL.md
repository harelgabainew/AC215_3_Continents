# V3 source preservation and target context: pre-run protocol

**Experiment only, November 19, 2026.** All changes and run outputs for this task
stay in this new folder. V1, V2, production code, deployment and project documents
outside it are preserved. The outside-scope hash record checks this boundary.

## Why change the protocol?

V2 still omits first-person subjects, can discard a real clause when count/spans
disagree, and sometimes conflates a speaker's neutrality with the position of a
quoted proposition. Surface negation also produces an asserted stance when event
or location references are unresolved. These are interpretation failures rather
than failures of source-ID validation alone.

V3 retains the same semantic output fields but adds inspectable review decisions:

```mermaid
flowchart TD
  I[Supplied main post and attributed comments] --> C[Jev classification and count hint]
  C --> S[Jev initial verbatim span proposals]
  S --> R[Jev bounded source-span review]
  R --> K[Validate and retain each usable reviewed span]
  K --> A[Jev attribution, endorsement and proposition stance on final spans]
  A --> V[Reconstruct and validate output from recorded decisions]
  V --> O[Claims, classification, review history and uncertainty]
```

Review runs for each positive-count source, including apparently valid initial
spans. It can select complete original token boundaries, reject interaction
metadata or unused slots, and report unresolved boundaries or incomplete coverage.
Duplicate/invalid slots must not erase another valid source span. The original
count, initial choices and reviewer choices remain available; corrected count or
coverage disagreements remain visible as partial/uncertain outcomes.

Review is bounded by the initially selected slot count, up to six. It is not an
unbounded recovery loop. A zero-count result does not enter span review, and a
reviewer cannot add more slots than initially proposed. These limitations remain
testable sources of under-extraction. There are no automatic inference retries.

No words are inserted or inferred by deterministic repair. Subject, negation,
date and quantity boundaries must be selected from original source tokens.
Attribution is assigned only after final span review, so it applies to the text
actually emitted. Non-economic but substantive opinions/facts remain retainable;
interaction metadata is separate from domain content.

## Stance and context

Comment stance concerns the current speaker's position. Proposition stance
concerns the content of that proposition before the current speaker endorses,
rejects or merely reports it. V3 uses separate option descriptions for these
questions so a speaker's withholding does not define the quote's content stance.

Additional structured context choices distinguish references resolvable from
the supplied post/replies from insufficient event/place/target context. An
insufficient-context selection compiles to explicit `unclear`, retaining the
raw stance choice and the reason. This is a model-selected context assessment,
not a keyword ban on pronouns. Direct replies with resolvable pronouns should
retain their stance. Neutral metadata/questions/unrelated content need not be
forced into a polarized target interpretation.

The original 0.65 selected-probability convention remains uncalibrated. Low
confidence is recorded rather than treated as a truth probability. Human review
of ambiguous stance policies is still needed; no such review is invented here.

## Frozen comparison

Compare unchanged V2 and V3 on the same 20 complete discussions: six original,
eight V2 contrast threads, and six new V3 targeted threads. The new threads were
authored after V2 findings and frozen before the new provider run. Their automated
consistency review is not independent human ground truth or a held-out benchmark.

Both variants share the same model, existing client and unchanged evaluator.
Alternate variant order by case index. Report all three groups separately and
overall; retain errors, missing claims and abstentions in denominators. Preserve
the earlier V1/V2 source, labels and evidence. A fresh V2 run is the comparator,
since the previous answers are not assumed deterministic.

Four calls per positive-count source require a new experimental ceiling of
**20 calls per discussion**, versus the previous 16. Both arms receive the same
20-call ceiling, 180-second session, 700,000 serialized request bytes and 150,000
reported tokens. The token ceiling can be crossed by one response before further
calls stop. Record actual calls/tokens/latency to expose the cost of review.

## Predeclared assessment

The primary checks are exact source-span preservation, no ungrounded source
attribution, and correct separation of comment/claim stance. Report missing and
unmatched spans separately: one truncated span creates a missing expected span
and an unmatched prediction, not necessarily invented content.

Continue with V3 only if its combined expected-span recovery and attribution
do not decline, unmatched spans decrease or stay equal, and comment/claim stance
does not decline against the fresh V2 baseline. Inspect original and new groups
and all named failure families even when the combined criterion passes. A dropped
negation or missing genuine factual clause remains important despite aggregate
improvement. Any tradeoff or remaining failure must be stated explicitly.

This is an experiment-continuation rule, not a production acceptance threshold.
Do not reinterpret a correct `unclear` as an error merely because it makes output
partial. Do not change expected labels or tune thresholds after observing outcomes.
If a variant regresses, preserve and report the result instead of silently
replacing its run. Production integration and the two case builders remain later
work, outside this authorized experiment.

## Validation and evidence

Offline tests cover source offsets, duplicate/unusable slot isolation, count and
review audit consistency, model-selected context overrides, quote stance versus
endorsement, unchanged baseline modules, budgets and paired scoring. Scripted
answers do not establish semantic model quality. Real-provider requests/responses,
source/lock snapshots and manifests establish what actually ran.

CLI output directories must be inside this experiment folder and must be new.
Compact snapshot names avoid Windows path-length failures. Credentials stay in
the existing backend environment; only synthetic discussion data is recorded.
No FRED/RAG/ERE, generation, UI, deployment or training action is performed here.
