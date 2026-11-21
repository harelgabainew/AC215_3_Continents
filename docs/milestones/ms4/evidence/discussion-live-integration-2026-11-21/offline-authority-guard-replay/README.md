# Offline replay of the final observation-authority guard

November 21, 2026. Evidence class: **offline component validation using actual
saved provider outputs**, not new generation, a whole-job replay, a live/cloud
test, or independent human semantic acceptance. **No provider calls were made.**

[Reproducible script](replay.py) and [full results and hashes](results.json).
The script runs the final production `generate_role` boundary over twelve actual
raw outputs and their recorded model/token receipts. It preserves each original
discussion record and the recorded other roles, including the original
support/oppose content used as arbiter input. Socket and HTTPX send entrypoints
are patched to fail if invoked; a control stub rejects provider-control access.
The injected generator returns only the stored raw JSON and receipt.

The four source jobs are:

- [Run 06 descriptive follow-up](../docker-live-06/5290d6a3135af48e1249952754033917.json).
- [Run 05 broader conclusion](../docker-live-05/56da44e921e1bbe18b74781f8bd423d7.json).
- [Run 05 normative priority](../docker-live-05/9a4580e2eb72a3f88ac8adfa3140311f.json).
- [Run 05 ERE and causal question](../docker-live-05/f118656446810a217b2c49e68745b62f.json).

## Observed changes

| Recorded job | Role | Historical status | Final-guard offline status |
| --- | --- | --- | --- |
| Descriptive follow-up | support | completed | rejected: `uncited_observation_authority_rejected` |
| Descriptive follow-up | oppose | completed | completed, unchanged |
| Descriptive follow-up | arbiter | completed | rejected: `uncited_observation_authority_rejected` |
| Broader conclusion | support, oppose, arbiter | completed | all completed, unchanged |
| Normative priority | support, oppose, arbiter | completed | all completed, unchanged |
| ERE and causal question | support, oppose, arbiter | completed | all completed, unchanged |

**Twelve outputs inspected: ten remain completed, two are rejected, exactly two
statuses change.** Both rejected replay roles have empty summary, contribution and
conclusion arrays. The ten accepted replays preserve the exact recorded narrative
arrays. All original job and generation-capture SHA-256 hashes remain unchanged.
No historical job, role, budget, token receipt or provider artifact was rewritten.

The two known regressions are recorded with narrative text, JSON pointers and
resolved citation evidence in `results.json`:

1. Run 06 support's C assessment says its numbers are consistent with official
   series data, but cites only C's source and unresolved claim. Neither citation
   has checked observations.
2. Run 06 arbiter's second conclusion says C's figures mirror the observed change,
   but omits the post's checked claim citation. None of that narrative's listed
   citations supplies the observations supporting the comparison.

The missing official-data reference in both cases is `claim:post:C1`. A
source-specific contribution cannot be repaired by adding another source's claim;
such comparisons belong in global prose with the appropriate source and checked
claim citations. The guard now withholds these two recorded phrasings.

## Source and reproduction record

Production generation source SHA-256:
`0b9c379f4ec265fbcdb74209b65b0ab5280e9e1b9f4dcda75b2d7b422a734a01`.

The results also pin the shared discussion/base contract files, replay script,
each original job and each generation capture. The script verifies production
source and historical input hashes again at completion. It validates that raw
output narratives match the original published roles and that replay prompt
evidence preserves the target, original sources and frozen evidence revision.
Arbiter replay additionally checks equality of the actual recorded case outputs.

Run `replay.py` with the API component's locked Python environment. It refuses to
overwrite `results.json`; a later replay should copy the script into a new sibling
evidence directory and preserve this run. The relative repository/source paths
are resolved from that evidence location. This evidence does not claim a new
worker configuration revision or new real-provider output after the guard edit.

## Narrow static audit and acceptance limits

The check is a targeted rejection rule, not an entailment evaluator:

- It applies to contribution **assessments** and global **conclusions**, not every
  narrative field. Summaries are outside this particular check.
- It recognizes a specific ordered phrase family such as "consistent with",
  "matches", "mirrors", "aligns with" or "corresponds to", followed within a
  bounded character span by "official", "verified", "observed" or "recorded".
  Other paraphrases, reversed clauses or separated wording can evade it.
- A cited claim with a supported/refuted result and observations satisfies the
  observation-presence condition. The rule does not prove that those particular
  observations support every statement, measure, time period or source comparison
  in the narrative. An unrelated checked citation is not made semantically valid
  merely by passing that condition.
- Lexical matching can reject benign wording or miss unsupported authority
  expressed differently. This replay shows no unexpected rejection among the ten
  other selected outputs; it is not a broad false-positive/false-negative study.
- It does not assess opinion quality, source scope, logical validity, causality,
  completeness of every citation, or all possible forms of factual promotion.

The arbiter outputs were independently revalidated with their **original recorded
other roles**, as requested. In a new production execution, an earlier rejected
support role can prevent arbiter generation altogether. Therefore these component
results must not be presented as a hypothetical new whole-job state or as proof
that a live worker reran the rejected arbiter.

**The semantic release gate remains open.** The two observed signatures are now
contained under offline replay, but the original accepted artifacts remain
historically defective, general source-authority correctness is unproven, and
there is no independent human acceptance or new paid final-guard run. All replay
role objects retain `semantic_status=not_evaluated`. See the broader
[semantic review](../SEMANTIC_REVIEW.md) for the preserved successes, failures and
remaining calibration findings.
