# MS4 discussion decisions

**Original direction recorded November 19; current dispositions reconciled November 21.**
User choices and executed implementation are distinguished from teammate approval
and broad milestone acceptance. See [current status](STATUS_MS4.md).

## Confirmed product direction

**Decision-maker/source:** Harel requested a main post with attributed comments,
Jev classification, reused factual verification and applicable ERE, followed by
two separate case-building agents and an arbiter. After discussing the TA's
questions about who the people are and how they differ, Harel authorized creating
this design and updating the plan with "ok so lets do it".

The latest direction supersedes the November 16 **one-organizer/two-cases**
proposal. That original requirement remains preserved in
[MS4_NOTES.md](MS4_NOTES.md); this is a dated change, not a correction of history.

| ID | Decision or current disposition | Authority and remaining work |
|---|---|---|
| D1 | One explicit main post/argument plus supplied, attributed comments. The first version does not generate fictional discussion participants. | Harel's requested flow and approved role clarification. Structured manual input first is the implementation recommendation; parsing/import UX is not implemented. |
| D2 | Stance, relevance, content properties and factual outcomes remain separate. Preserve mixed comments, attribution and uncertainty. | Approved design direction; field enums/contracts are implemented; independently reviewed label definitions and general quality thresholds remain evaluation work. |
| D3 | Separate discussion request/result/job API implemented, preserving the single-person route. | Implemented as discussion-1.0 job routes, exported schemas/types, runtime guards and a separate Live workspace. Existing /analyze and Demo are preserved. |
| D4 | **Two separate roles/calls:** supporting case builder and opposing case builder, each receiving the same versioned evidence package. An arbiter receives both cases and their underlying evidence. | Harel's explicit November 19 change. Replaces the one-organizer proposal. A role can report insufficient evidence; no forced balanced case or winner. |
| D5 | User selected Vertex Gemini 3.8 Flash for separate support, oppose and arbiter calls; Jev remains classification/extraction. | User approved up to US$5 validation. Actual bounded runs completed; US$0.811574 accounted. No independently trained role models or held-out quality acceptance claimed. |
| D6 | Reuse current ERE only after factual gates and profile eligibility. Broader ERE improvement remains a separate scientific decision. | Existing runtime boundary; no new ERE method or expanded coverage selected here. |
| D7 | Product arbiter and evaluation judge remain distinct responsibilities. | Preserve the plan's distinction; judge validation and any refusal-training model remain open. |
| D8 | Begin with a labeled discussion-classification experiment; freeze expected outputs before model trials. | Approved next planning direction. Development experiments and bounded runtime protocol executed; production quotas implemented. Independent acceptance data/thresholds and tested quality monitoring remain open. |
| D9–D11 | Course-source mapping, teammate ownership and release authority remain as recorded/open in the plan. | User authorized main publication and deployment in the existing team project/state. Main publication/CI completed; cloud access remains blocked. No teammate assignment, lecture/mockup identification or scope waiver inferred. |

## TA feedback and design response

Source: feedback pasted by Harel in this conversation on November 19. The meeting
date was not supplied. The TA asked who creates the people, what differentiates
them and what logic they use from an architectural perspective. This is feedback
on clarity, not a new independently verified course rubric.

Our response is the [discussion design](DISCUSSION_DESIGN.md):

- Supplied post authors/commenters are source participants. Labels are not verified
  real-world identities and confer no access rights.
- Jev classifies/extracts; the existing engine verifies eligible factual claims.
- Supporting/opposing agents are application-defined AI roles, not invented human
  personas. Role instructions and output rules differ; evidence access is shared.
- The arbiter compares both cases against original evidence and preserves uncertainty.
- UI labels distinguish **Discussion participants**, **Supporting case**,
  **Opposing case** and **Assessment**.

## Original November 19 implementation checkpoint (historical)

Build the classification/attribution experiment first, using the design's proposed
input/output shapes and a representative labeled set. Demonstrate one main post
plus a small number of comments with original spans, reply targets, multiple
classification fields and source-owned extracted claims. Do not attach case
generation to unreliable ownership/classification output.

After that checkpoint, connect a shared factual-processing budget and optional
ERE; then integrate both case builders and the arbiter after provider feasibility
and evidence-reference checks pass. Four comments is a proposed initial example
bound from the plan, not measured serving capacity or a permanent product limit.

No production code, provider request, training run or deployment was made as part
of this planning update. Existing evaluation/relative-date implementation evidence
remains separately linked from the [MS4 index](README.md).
