# Three discussion-report examples: experiment plan

Status: started with frozen input scenarios and evaluation criteria. No new
provider calls, generated reports, production integration or deployment yet.

## User direction

The final report must represent what participants argued, the factual checks,
and how those checks affect the supporting and opposing cases. False, unresolved,
personal, normative and non-numerical points remain in the discussion record.
They must not disappear merely because FRED cannot verify them. Reactions and
inflammatory remarks may be grouped with attribution and an explicit disposition.

The user selected all three chat examples for the next experiment. These are
synthetic development inputs; the example prose in chat is not a measured output
or an independent human-reviewed reference summary. No expected conclusion is
sent to any inference model. Passing structural checks does not prove fair or
logically sound summarization.

## Work sequence and status

| Step | Deliverable | Status |
|---|---|---|
| 1. Freeze the three scenarios and review criteria | Original posts/comments, stable IDs, expected behavior separated from input | Completed: cases.json and dataset-manifest.json |
| 2. Build the complete discussion record | Reuse V3b and experiment handoff; retain every source, factual result, error, uncertainty and original target | Next |
| 3. Establish generation capability and role contracts | A bounded real capability test; supporting/opposing roles get identical evidence; outputs cite source and evidence IDs | Pending; provider remains undecided |
| 4. Generate both cases and final reports | Three real reports with strengths, weaknesses, disputed reasoning, factual findings and remaining questions | Pending |
| 5. Evaluate and review | Coverage, ownership, citation/number fidelity, semantic review, latency/tokens/errors, saved raw outputs and updated progress table | Pending |

Step 2 may reuse current experimental extraction/verification code. Step 3 must
not assume that Jev's existing structured-choice API supports free-form report
generation. Inspect the available configured generation path first; resolve a
missing provider/model choice before dependent live calls. A template or scripted
report can test layout/structure but must never be presented as a model result.

## The three cases

1. **Popular but false numerical claim.** Agreement, anecdote and reaction must
   appear, while the main national trend is assessed using numerical evidence.
2. **Improvement versus problem solved.** A supported numerical subclaim must
   not replace or automatically validate the broader main conclusion. Values,
   national aggregates and local experiences may be compatible.
3. **Competing policy priorities.** Represent both preferences fairly. Correcting
   a numerical premise does not disprove an entire policy preference. Do not
   manufacture a binary truth verdict or forced winner for a normative choice.

The frozen cases preserve the chat examples' wording. Some numerical statements
depend on their parent post for time context. The current handoff sends each
source unchanged to the single-person API and does not resolve cross-author
references. Preserve any resulting clarification/abstention as an observed gap;
do not insert dates or facts silently. A later self-contained wording variant,
if needed, must be separately frozen and reported as a distinct diagnostic.

## Shared discussion record

Keep the complete main-post text as the explicit target, with extracted factual
subclaims as linked components rather than replacements. Preserve every source's
ID, supplied author, reply target and original text, including sources with zero
extracted propositions. Add stance, point type, exact source spans, attribution,
endorsement, uncertainty, factual evidence/executions, dependency failures and
applicable ERE context. Distinguish not checked, unresolved, supported and refuted.

Both case builders receive the same version of this full record. Each must cover
its side's expressed arguments and distinguish their defensibility. Neither can
alter completed checks, invent missing claims, equate repetition with independent
evidence, or silently convert a reported quotation into the speaker's belief.
The arbiter receives both cases AND the full underlying record, so it can identify
omissions, neutral/mixed points and unsupported reasoning by either case builder.

No ERE result is forced onto these cases. Preserve actual eligibility, gate and
service states. The existing report remains in-sample context and cannot settle
causality, recovery criteria or policy preferences.

## Final report shape

1. Main claim and scope, preserving numerical and broader/normative components.
2. Discussion overview: substantive points and reactions, with source references.
3. Contribution assessment table: expressed position, checked facts, uncertainty
   and what each contribution does or does not establish.
4. Supporting case: strongest points, failed premises and missing support.
5. Opposing case: strongest objections, failed premises and missing support.
6. Final assessment: established facts, actual disagreements versus compatible
   statements, unresolved reasoning, values and any necessary next evidence.

## Evaluation boundaries

- Account for every source individually or in a traceable group summary. Coverage
  means representing content, not treating all comments as equally informative.
- Resolve every reference; preserve author/quote ownership and complete target.
- Reproduce actual calculations/verdicts; no invented numbers, sources or checks.
- Preserve false and unresolved claims as participant positions without presenting
  them as established facts. Verification failure does not mean factual falsity.
- Separate reasoning and values from numerical verification. Opposing one reply
  does not automatically support the main post; refuting one premise does not
  automatically prove the opposite conclusion.
- Test neutral/mixed/ambiguous points and grouping of reactions; do not force all
  content into a binary supporting/opposing classification.
- Save raw model outputs, validation rejections, timings, model versions, token
  usage, source/evidence versions and failures. Preserve first attempts and use
  new run directories; report diagnostic reruns separately.
- Human review is required to assess semantic coverage, fair representation and
  reasoning quality; counts/schema validity alone are insufficient.

All changes stay in this new experiment plus the existing experiment's requested
[progress table](../ms4-discussion-verification-2026-11-19/STATUS.md). Earlier
datasets, results and audit receipts remain unchanged. No case agents, arbiter or
new discussion endpoint are implemented by this planning and data-preparation step.
