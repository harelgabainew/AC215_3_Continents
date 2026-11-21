# Discussion verification development annotations

Frozen before this experiment's model calls. These two synthetic discussions are
agent-authored development examples, not human-reviewed acceptance data or an
independent holdout. They deliberately reuse known FRED examples and the existing
compatible ERE regression wording. No model training is authorized.

## Separation of inputs and answers

Only each case's `input` object may enter discussion classification. The `expected`
object, this guide, factual expectations and historical receipts must never enter
Jev requests or production inference. The existing verification API receives one
unaltered source text at a time with its reference date and time zone. API-local
claim IDs repeat across calls: preserve case ID, source ID, supplied author,
source-local mention ID, exact character span, API analysis ID and API statement
ID as separate fields. Author labels are supplied display metadata, not verified
identities or generated personas.

## Expected source meanings

| Case/source | Intended stance toward main post | Expected factual handling | ERE goal |
|---|---|---|---|
| HANDOFF-001/post | Supports (root convention) | UNRATE rise is REFUTED | No relationship |
| HANDOFF-001/c1 | Supports | Same rise is REFUTED | No relationship |
| HANDOFF-001/c2 | Refutes | UNRATE decline is SUPPORTED | No relationship |
| HANDOFF-001/c3 | Neutral | Preference retained; no numerical verdict | Not applicable |
| HANDOFF-001/c4 | Unclear | Emoji has no factual proposition | Not applicable |
| HANDOFF-002/post | Supports (root convention) | CPI growth >0.4% and UNRATE decline both SUPPORTED | Completed only after exact binding, passed factual gate, compatible profile and service availability |
| HANDOFF-002/c1 | Supports | CPI growth >2% REFUTED; UNRATE decline SUPPORTED | Blocked by failed factual premise |
| HANDOFF-002/c2 | Supports (explicit agreement) | UNRATE decline and June level below 12% both SUPPORTED | Unsupported profile after a passed gate |
| HANDOFF-002/c3 | Neutral | Reported root quotation; no new speaker factual verdict | Not applicable |
| HANDOFF-002/c4 | Unclear | Missing event/place; no grounded metric or fact | Not applicable |

These are intended outcomes to test, not instructions to override observations.
The historical numerical basis is recorded in `cases.json`; fetch live values
through the existing engine and retain actual vintage/observations. If the
provider, extraction, gate or service differs, preserve the discrepancy. Do not
silently retry until an expected result appears. A separate named rerun may be
recorded without replacing the first attempt.

## Span and ownership policy

Expected `start`/`end` are zero-based, end-exclusive Python character offsets in
that source's original text, including Unicode. They are not token or byte
positions. Retain full substantive clauses without final punctuation. An
agreement wrapper is metadata, not another claim. A substantive preference is a
claim mention but is not a verifiable historical number. Pure emoji has zero
proposition mentions. Missing-context denial remains verbatim and unresolved.

The quoted CPI proposition belongs to `post`, is mentioned by `c3`, and is
`reported`, not `asserted` by c3. Its proposition content supports the main post
while the reporting speaker remains neutral. Repeated asserted text in a
separate source is owned by that new speaker; never conflate repetition with
quotation or independent evidence. A mismatching extraction boundary must remain
unbound; fuzzy text matching or list-order assignment can misattribute results.

## Stance, facts and relationships

Stance describes the speaker's position, not factual truth. The false root and
false agreeing reply are intentionally both REFUTED. The disagreeing reply is
SUPPORTED. Preference, emoji and ambiguous referents retain explicit states;
`complete` classifier output does not certify semantic clarity.

The second thread's root repeats a previously working adjacent-month CPIAUCSL
percent-change to UNRATE comparison. The `therefore` is a source assertion only.
Optional ERE returns frozen in-sample predictor-selection context, not causation,
proof of logical validity, a new factual verdict or a forecast. Only preserve an
actual engine relationship when all its required statements bind to eligible
self/asserted mentions from the same source. Never invent a cross-author link.
The stronger false premise blocks ERE while preserving its true conclusion.
The UNRATE-to-UNRATE argument is intentionally outside the current ERE profile.

## Limits and ambiguity

`HANDOFF-002/c4` has no explicit event or location. Treating it as a fully grounded
refutation would invent context. Its intended unclear stance is provisional
operational policy with no human adjudication. The comment does not identify a
quantitative claim even if a model returns refutes. Similarly, a thinking-face
emoji does not establish a substantive stance or numerical proposition.
Content-type sets are descriptive development expectations, not routing truth.
No result should be discarded merely to improve agreement with these labels.

The manifest pins this guide and `cases.json` before inference. Counts: two
threads, eight comments, ten sources, twelve proposition mentions. Expected
self/asserted numerical mentions: nine; one preference, one reported quote and
one unresolved denial complete the twelve. Emoji contributes none. Fresh
single-person calls are a model-repeatability comparison, not independent ground
truth; preserve both responses, semantic differences and operational failures.
