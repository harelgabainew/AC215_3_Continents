# Review the three discussion reports

Steps 2-5 are complete as an experiment: complete records, real supporting and
opposing agents, real arbiter reports, tests and assistant review.

**All three drafts need revision before integration.** Their structure and
evidence provenance passed; their generated reasoning still contains errors.
Each review copy starts with specific notes and then includes the unchanged
original model report. User review is pending.

| Open the review copy | What this example tests | Main issue found |
|---|---|---|
| [1. Popular but false unemployment claim](reviewed-reports/SYNTH-001.md) | Agreement, an anecdote and a reaction alongside a correct numerical refutation | The model promotes an unresolved opposing comment and misattributes anecdotal support. |
| [2. Improvement versus problem solved](reviewed-reports/SYNTH-002.md) | Distinguishing a claimed numerical improvement from a broader recovery conclusion | Some sentences drop uncertainty or overstate what a local anecdote establishes. |
| [3. Competing policy priorities](reviewed-reports/SYNTH-003.md) | Employment, purchasing power and a conditional severity argument | The model sometimes treats normative preferences as claims lacking numerical proof. |

What is verified about this run:

- All 15 original sources were preserved; all nine role outputs passed structure
  on their first attempt. Both case agents received the same evidence, and each
  arbiter received both cases plus that record.
- Only one numerical verdict was resolved: the dated first main post was refuted.
  The other numerical assertions must not be presented as verified facts.
- [146 offline tests passed](offline-tests-final-v3.json), and the
  [generation/evidence integrity audit passed](audit-reports-05-final.json).
- No production integration, training, deployment or Git push was performed.

Read the [concise findings](FINDINGS.md), [detailed semantic review](SEMANTIC_REVIEW.md),
or [updated progress table](../ms4-discussion-verification-2026-11-19/STATUS.md).
The [copy manifest](review-copies-manifest.json) verifies that every original report
body remains byte-for-byte unchanged beneath its review notes. The supplemental
relationship tables correct display omissions without changing saved model output.

The next step is to review this format, then improve attribution, uncertainty and
normative reasoning in a new experiment with a separately frozen challenge set.
