# Discussion acceptance-set preparation — November 21

User requested an independent evaluation set and GitHub publication. This change
prepares a **prospective candidate**, preserving the existing application/prompt
baseline. It does not claim completed independent evaluation.

## Delivered

- [40 new synthetic discussions](../../../../../golden_dataset/discussions/acceptance-v1/README.md),
  124 attributed sources, ten four-case diagnostic strata, two maximum-comment cases.
- Separate label-free requests, proposed source labels, selected quotation spans,
  factual check specifications, role-review requirements and empty human reviews.
- Frozen hashes, an annotation guide, input-only reviewer packet and prospective
  protocol. Existing development/golden data and historical results are unchanged.
- Standard-library integrity/lexical-overlap/export/provisional-scoring tooling,
  adversarial evaluator tests, actual request-contract validation and offline CI.

## Executed checks

The machine-readable [validation receipt](validation.json) identifies the commands,
candidate inputs/tool hashes and results. [Overlap screening](overlap.json) reports
the declared corpus size/signature, excluded short texts and actual match lists.
The [initial log](offline-tests.log) and [final confirmation](offline-tests-final.log)
record evaluator, data integrity, discussion contract, existing argument-evaluator
and runtime-artifact-audit regression checks. The final test allows genuine later
human review records while continuing to forbid automatic acceptance.

The lexical screen found no exact/near matches under four-word-shingle Jaccard
rules. It covers declared JSON text fields, not every string in every source file,
semantic similarity, private datasets or hosted-provider pretraining. Shared topics
are deliberate. A clean screen is not a claim of zero leakage or independent authorship.

No Jev, Vertex or FRED call, training, application/prompt edit, deployment or UI
example change was made for this set. Tests using synthetic scorer outputs test
the evaluator only; they are not model predictions or accuracy measurements.

## Still required

The same implementation assistant authored the cases and labels; it knows the
prior development history. **Zero cases have independent human approval.** Two
reviewers must label the input-only packet, preserve disagreement and adjudicate
before outputs are inspected. Reviewer identities are not invented here.

Empirical facts need frozen independent observations/arithmetic. Selected mention
checks are not exhaustive extraction labels; retrieval relevance and report
faithfulness require separate annotation/review. The scorer deliberately reports
provisional agreement and never grants overall acceptance. Proposed thresholds
need pre-run ratification. Model evaluation must preserve the existing cumulative
spending ledger and use an isolated store; it was not started by this task.

W6/G1 remain partial. After outputs are used for tuning, these cases become exposed
regressions and a new held-out candidate is needed. See [current MS4 status](../../documents/STATUS_MS4.md).
