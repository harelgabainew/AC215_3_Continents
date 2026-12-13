# Discussion acceptance candidate v1

**November 21, 2026: 40 synthetic discussions, 124 sources; frozen candidate,
not an independently reviewed benchmark. No Jev/Vertex/FRED inference was run on
these cases during creation.** The implementation assistant authored the inputs
and proposed labels. It has seen the implementation and prior development
history. New wording and a lexical overlap screen do not establish independent
human authorship or independence from model pretraining.

The requested independent evaluation set now has a concrete reviewable package.
Its **independent acceptance gate remains open** until human labeling/adjudication,
numeric evidence preparation and a frozen-candidate evaluation are complete.
Do not tune prompts, train models or create UI examples from this directory.
After inspecting model failures on these cases, treat them as exposed regression
data for subsequent development; acquire a new untouched acceptance set.

| File | Purpose |
|---|---|
| [inputs.json](inputs.json) | Only 40 case IDs and actual `discussion-1.0` requests; supplied participants are synthetic |
| [annotations.json](annotations.json) | Proposed stance/relevance/content labels for every source, selected exact quotation spans, numerical check specifications and report-review requirements |
| [reviews.json](reviews.json) | Empty two-reviewer/adjudication records; no fabricated reviewer identity or approval |
| [REVIEW_INPUTS.md](REVIEW_INPUTS.md) | Readable input-only packet for independent labeling; derived from the frozen inputs |
| [LABEL_GUIDE.md](LABEL_GUIDE.md) | Operational label meanings, attribution, factual oracle policy and semantic review rubric |
| [PROTOCOL.md](PROTOCOL.md) | Freeze, review, split/exposure policy, evaluation denominators, proposed screening targets and provider boundaries |
| [manifest.json](manifest.json) | LF-normalized hashes of inputs, labels and protocol; publication baseline and authorship limits |

The ten strata each contain four separately written scenarios: policy/values,
numerical disputes, quotations/ownership, reply chains, reactions/irrelevance,
abuse/substance, untrusted instructions, dates/units, relationships/ERE, and
unsupported/uncertain claims. Two discussions exercise all four comments. Shared
topics/metrics with development are intentional; this is not unseen-topic testing.

From the repository root:

```powershell
# Offline integrity and label/review coverage; standard-library Python only.
python scripts/discussion_acceptance.py validate
python -m unittest tests.unit.test_discussion_acceptance -v

# Use the locked API environment to validate every request with the real schema.
uv run --project services/api --locked python scripts/discussion_acceptance.py validate --contract-check

# Screen declared Git-visible historical JSON text fields; no model calls.
python scripts/discussion_acceptance.py audit-overlap --output artifacts/discussion-overlap-new.json

# Label-free input file, compatible with the existing development runner.
# Export does not execute a job and does not certify independent acceptance.
python scripts/discussion_acceptance.py export-inputs --output artifacts/discussion-inputs-new.json
```

Output paths must be new. These commands do not alter frozen bytes, run training,
spend provider funds or start cloud jobs. Runtime Docker stages copy application
code explicitly and exclude `golden_dataset`; the test stage may include it for
offline integrity checks. The existing runtime-artifact audit rejects this path
in serving images. Training boundaries are reviewed separately; Git storage is
not access control and reviewers/developers can see the annotations.

For eventual output scoring, use
`python scripts/discussion_acceptance.py score --predictions PATH --output NEW_PATH`.
Prediction format is documented in [the protocol](PROTOCOL.md#prediction-format).
The scorer reports **provisional label agreement only** and never automatically
passes overall acceptance. It does not grade free-text entailment or silently
convert successful role completion into narrative correctness.

## Complete the human review

Each reviewer saves an independent labeled sheet using `REVIEW_INPUTS.md`, case
IDs and the label guide. Then compare with the proposals and retain disagreements.
If labels need correction, create a new frozen version before any inference.
Do not edit v1 answers after seeing a model response.

For an accepted case, fill both `reviewer_a` and `reviewer_b` plus `adjudication`
in `reviews.json`. Each record needs `reviewer_id`, ISO `reviewed_at`,
`decision: "accept"`, `notes` linking the actual label sheet/disagreement resolution,
and `inputs_sha256` / `annotations_sha256` copied from the frozen manifest. Use
two different actual people for the first two records; an adjudicator may be one
of them. Change the case status to `accepted` only after that review occurs.
Disputed/pending cases keep those statuses. Passing the recorded-review check
does not automatically approve the factual oracles, model run or release.

See [the creation evidence](../../../docs/milestones/ms4/evidence/discussion-acceptance-set-2026-11-21/README.md)
and [MS4 remaining work](../../../docs/milestones/ms4/documents/STATUS_MS4.md).
