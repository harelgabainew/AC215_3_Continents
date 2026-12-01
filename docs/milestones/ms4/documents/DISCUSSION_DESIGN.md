# Discussion participants, AI roles and first implementation slice

**November 21 implementation:** The original design below is preserved. Discussion
Live now runs through durable jobs and three Vertex roles; see the [implemented flow](../../../architecture/discussion-verification-flow.md)
and [original-plan gaps](STATUS_MS4.md). This is not a new participant/persona generator.

**Original design direction recorded November 19, 2026; historical proposal details follow.**
This document makes the user-approved direction concrete and answers the TA's
question about who the "people" are, who creates them and what makes them different.
The detailed fields, bounds and acceptance protocol below are implementation
proposals; they do not record teammate sign-off or completed discussion execution.
See the [MS4 plan](PLAN_MS4.md), [decision record](DECISIONS.md) and
[collected requirements](MS4_NOTES.md) for scope and decision provenance.

## 1. What exists and what we are adding

The [current application](../../../architecture/argument-verification-flow.md)
checks one person's argument, including multiple extracted statements. Eligible
claims receive independent FRED-backed calculations; compatible passed
relationships can attach the existing optional ERE diagnostic.
The [evaluation integration](../evidence/evaluation-integration-2026-11-19/README.md)
and [last-month fix](../evidence/relative-month-integration-2026-11-19/README.md)
are implemented local changes. They do not establish working discussion analysis.

The next addition is a main post plus attributed comments, followed by discussion
classification, shared factual processing, two case builders and an arbiter.
This document creates no endpoint, model, agent runtime, training job or deployment.

## 2. The people come from the supplied discussion

The post author and commenters are source participants. The application preserves
their supplied words and labels; it does not generate fictional people for the
first discussion release. An author label is display metadata, not proof of a
real person's identity, an authenticated account or authority to act for them.

Start with structured manual input: one explicit main argument and comments with
author labels and reply references. Social-media importing, scraping, account
verification, OCR and automatic transcript-boundary inference are separate scope.
Synthetic discussions used for development must be labeled as synthetic data.

The supporting agent, opposing agent and arbiter are **application roles**. They
produce labeled AI outputs rather than additional human comments. Different roles
can use separate calls to the same model with different instructions and output
contracts. They do not require invented personalities or separately trained models.
The generation provider is undecided: today's Jev adapter proves structured
selection/extraction, not free-form case generation. Resolve D5 with a real
capability experiment before promising that Jev writes the cases and assessment.

## 3. Role contracts and decision rules

| Role | Input | Output | Decision rule |
|---|---|---|---|
| Post author/commenter | User-supplied text, author label and thread position | Original source material | Preserve text and attribution; the system does not invent their beliefs or words. |
| Jev discussion analysis | Explicit main target, post, comments, reply context and shared reference clock | Stance/content labels, source-owned statements, relationships and uncertainties | Classify relative to identified targets; extract assertions without deciding their numerical truth. |
| Existing factual engine | Eligible typed claim, indexed metric candidates and source context | Observations, calculation, eligibility and independent factual verdict | Deterministic checks control numerical results; retrieval relevance is not truth. |
| Optional ERE stage | Passed factual relationship gate and compatible metric/profile request | Versioned statistical context or an explicit unavailable/unsupported state | Keep the current narrow in-sample diagnostic separate from causality and factual verdicts. |
| Supporting case builder | Main target and the complete validated evidence package | Strongest defensible supporting case, citations and limitations | Use supporting evidence faithfully; acknowledge contradictions and missing support. |
| Opposing case builder | The same target and same evidence-package version | Strongest defensible opposing case, citations and limitations | Use opposing evidence faithfully; acknowledge contradictions and missing support. |
| Arbiter | Original sources, both validated cases and the same underlying evidence | Comparison, established facts, disputed reasoning, unresolved issues and limitations | Assess evidence and reasoning; do not vote by comment count or overwrite verified values. |
| Independent output validation | Proposed case/assessment plus authoritative IDs and records | Accepted output or a structured rejection | Enforce structure, reference ownership and factual consistency outside the generator. |

Both case builders may conclude that their assigned side lacks defensible evidence.
Neither must fill a word quota, invent a counterargument or manufacture balance.
Schema/reference validation can reject missing IDs, ownership errors and changed
numeric fields. It cannot by itself prove that free-form reasoning follows from
the evidence; semantic evaluation and reviewed examples remain necessary.
Shared factual support does not prove that a speaker's causal explanation follows.
The arbiter is a product component; an evaluation judge used to score its outputs
is a separate role with its own validation requirements.

## 4. Proposed architecture

```mermaid
flowchart TD
    Input[Main post and attributed comments] --> Validate[Validate IDs, sources, target and shared context]
    Validate --> Jev[Jev: stance, content, claims and links]
    Jev --> Facts[Existing factual verification for eligible post and comment claims]
    Jev --> Registry[Versioned shared evidence package]
    Facts --> Registry
    Facts -->|Compatible passed relationships| ERE[Optional ERE context]
    ERE --> Registry
    Registry --> Support[Supporting case builder]
    Registry --> Oppose[Opposing case builder]
    Support --> Guard[Validate both cases and references]
    Oppose --> Guard
    Registry --> Guard
    Guard --> Arbiter[Arbiter sees original evidence and both cases]
    Arbiter --> Check[Validate assessment]
    Check --> UI[Discussion, cases and assessment with inspectable evidence]
    Registry --> UI
```

The two case builders have different objectives but equal access to evidence.
There is no private evidence source for one side. Any later evidence expansion
must go through the shared verification layer and create a new package version
visible to both sides. The first slice has no autonomous debate rounds.
Separate roles do not imply separate containers; packaging remains a design choice.

## 5. Classification is multi-dimensional

| Proposed field | Values or representation | Meaning |
|---|---|---|
| `stance` | `supports`, `refutes`, `mixed`, `neutral`, `unclear` | Expressed position toward the specified main target. |
| `relevance` | `relevant`, `irrelevant`, `unclear` | Whether content bears on that target. |
| `content_types` | Multiple labels: argument, factual assertion, opinion, question, reaction | A comment can contain several kinds of content. |
| `inflammatory_present` | Boolean plus source-linked rationale | A content property, independent of truth and factual eligibility. |
| `claim_refs` | Source-owned statement IDs | Extracted claims, including unverified or unsupported ones. |
| `uncertainties` | Structured reasons and affected source spans | Missing context, ambiguous stance, quotation ownership or unsupported interpretation. |

Stance is not verification: a refuting comment may rely on a false number.
Keep its expressed opposition and its factual failure as different results.
An inflammatory comment can contain a checkable fact; a polite one can be wrong.
An emoji can express agreement without presenting an argument. It is not
automatically irrelevant. Sarcasm and ambiguous reactions may require `unclear`.

Mixed comments need claim-level stance where justified. A single comment can
contribute different claims to opposing cases; do not force all its content into
one side. Do not convert a question into an asserted fact or an opinion into a
FRED verdict. Irrelevant content remains visible with a reason and is proposed
to stay outside target-case synthesis; whether to verify it independently is an
open routing-policy decision rather than an implicit discard rule.

## 6. Ownership, targets and context

Proposed request structure includes `main_post`, ordered `comments`, a reference
date and an IANA time zone. Each source item has a stable ID and supplied author
label; each comment may have `reply_to`. IDs are local to an analysis and are
validated for uniqueness, existence, allowed direction and absence of cycles.
Use scoped statement IDs such as `post:C1` and `comment-2:C1` throughout facts,
relationships, ERE requests, case citations and UI selection.

Record both the reply target and stance toward the selected main argument.
Opposing a reply does not automatically imply supporting the post. If the main
post has multiple assertions, link stance to its specific extracted statement IDs
where possible; preserve `mixed`/`unclear` when the mapping is not justified.
Quoted text retains its source attribution and whether the current speaker endorses
it. Reply context may resolve a reference but must not transfer another person's
assertion, date assumption or quotation into the speaker's own factual claim.

Every extracted span points to the owning source text with validated offsets.
Changing the main target or any source invalidates derived results and case versions.
Keep one discussion-wide clock, acquisition vintage and budget rather than resetting
the existing limits for every comment. Model calls, tokens, FRED attempts, optional
ERE work, synthesis, cancellation and final response assembly share that budget.

## 7. Case and arbiter outputs

Each proposed case item contains its side, concise reasoning, source-statement
references, evidence/calculation references, and a disposition such as usable,
contradicted, unresolved or outside scope. A false supporting comment is retained
as a rejected basis, not cited as established support. Repeated or quoted claims
retain their mentions but do not become independent corroboration by repetition.

Proposed arbiter output:

```text
Main target and scope
Established factual findings [claim/evidence references]
Supporting case: strengths and weaknesses [case/evidence references]
Opposing case: strengths and weaknesses [case/evidence references]
Actual contradictions versus compatible statements
Unresolved questions, missing evidence and limits
Assessment of what the evidence establishes
```

A winner or discussion-level truth label is not defined for this first design.
The arbiter can state that neither case establishes its conclusion. Statistical
context must preserve its in-sample limits; neither agent may relabel it causal
proof. If a generator or validator fails, retain completed factual results and
mark the affected case/assessment unavailable. Never substitute a scripted demo.

## 8. Small illustrative discussion

This is **authored illustration, not a measured classification or FRED result**.

Main post: "Lower inflation means prices are falling."

| Source comment | Intended teaching point |
|---|---|
| "Exactly; lower inflation must mean lower prices." | Expressed support and an argument; no truth verdict follows from the stance. |
| "That conclusion does not follow: prices could rise more slowly." | Expressed opposition; conceptual reasoning is distinct from a dated numerical check. |
| "Ridiculous. CPIAUCSL rose between January 2020 and January 2021." | Inflammatory content can include a checkable assertion; its value must be verified. |
| "👍" | Possible supporting reaction with no extractable factual argument; context may leave stance uncertain. |

This illustration does not force ERE to run. The quantitative comment alone does
not supply a compatible passed relationship for the current ERE profile.

## 9. First implementation milestone

Start with a **discussion-classification and attribution experiment** in a dated
personal experiment folder. Its first output is reviewable classifications and
source-owned claims, without calling case generators or changing production routes.
One main post plus four comments is a proposed development example, not measured
capacity. Retain the plan's broader dataset goals; this small slice does not replace
independently reviewed acceptance data or determine final operating limits.

1. Define the input/output draft and annotation guide before observing model outputs.
2. Author representative complete threads: mixed stance, replies, quoted claims,
   sarcasm, inflammatory factual content, emoji reactions and missing context.
3. Record label provenance and reviewer disagreements; freeze cases before evaluation.
4. Implement bounded Jev structured classification/extraction in the experiment.
5. Evaluate attribution and stance/content dimensions separately; keep failed,
   uncertain and abstained cases in denominators. Report latency and provider errors.
6. Review observed failures before promoting contracts and the real discussion UI.

Acceptance checks for this first slice: original text/spans preserved; all source,
reply and target IDs valid; mixed/quoted ownership represented; content flags do
not erase facts; emoji-only comments create no fabricated claims; overflow and
uncertainty visible; no reference labels enter requests; no production imports
from experiments. Semantic quality thresholds must be agreed using development
evidence before opening acceptance data; no numerical target or result is claimed here.

Next sequence: classification/attribution → reusable factual processing and eligible
ERE → two evidence-grounded cases → arbiter and output validation. Provider
generation feasibility can be tested separately while classification work proceeds.

## 10. Explanation for the TA

This describes the proposed discussion design. Until it is implemented, present
the case builders and arbiter as planned roles; distinguish them from the existing
working factual-verification engine.

> The people are the authors of the supplied discussion. Jev classifies their
> positions and extracts their claims. Our existing engine checks eligible facts.
> Two AI roles then build supporting and opposing cases from the same evidence.
> Their instructions and output responsibilities differ; they may share one model.
> The arbiter compares both cases against the original evidence and explains what
> is established and what remains unresolved.

- **Who creates the people?** The input supplies participant labels and statements;
  the first release creates no fictional participants.
- **What makes the agents different?** Their assigned objective, instructions,
  output contract and validation rules, not an invented human identity.
- **Who generates their outputs?** A model invoked by the application; provider
  selection/capability testing remains open under D5.
- **Can a side have no case?** Yes. Insufficient or contradictory evidence is a
  valid outcome and must remain visible to the arbiter.
- **Is the arbiter another truth source?** It interprets the verified record and
  reasoning; independent factual results remain authoritative.
