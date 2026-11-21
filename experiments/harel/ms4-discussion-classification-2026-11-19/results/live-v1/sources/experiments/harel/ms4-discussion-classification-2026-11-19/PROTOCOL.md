# Discussion interpretation experiment protocol

**Local experimental implementation, November 19, 2026.** This draft is not a
shared application contract. No live discussion route, frontend, FRED request,
ERE request, supporting/opposing case generator or arbiter is added here.

## Questions and evidence

Can the existing hosted Jev structured-choice interface classify a supplied
discussion while retaining exact source ownership? What fails when stance,
quotation endorsement, reply context and content type are separate fields?

The six complete discussions in `cases.json` are agent-authored development
examples. Their expected labels and annotation guide are frozen before inference.
They are not training data, independently reviewed acceptance data, or a random
sample of real conversations. No success threshold is selected from this run.
One run cannot measure repeatability, calibration or production drift.

## Input and processing

`main_post` and `comments` contain supplied `id`, `author` and original `text`.
Comments may have `reply_to`, defaulting to the main post. Replies may refer only
to an earlier supplied source. A single `reference_date` and IANA `time_zone`
apply to the discussion. Only these input fields reach inference. Author labels
are untrusted display metadata, not authenticated identities.

```mermaid
flowchart TD
    I[Supplied post and attributed comments] --> V[Validate IDs, replies, clock and bounds]
    V --> C[Jev: classify each source and count propositions]
    C --> S[Jev: select verbatim token boundaries if count is positive]
    S --> A[Jev: attribution, endorsement and proposition stance]
    C --> Z[Zero propositions: retain classification]
    A --> G[Validate source offsets and mark uncertainty]
    Z --> G
    G --> O[Recorded discussion interpretation]
    F[Frozen development expectations] --> E[Offline evaluator]
    O --> E
```

The root and each comment receive up to three sequential calls. Context contains
the main target, current source and earlier sources. A later reply cannot rewrite
an earlier source's interpretation. The target in this version is the **whole
main post**, even for the two-proposition example; explicit per-root-claim target
links remain future work.

1. Select comment stance, relevance, five independent content flags,
   inflammatory reason category and proposition count.
2. Select start/end source tokens for each proposition, without paraphrasing.
3. Select original attribution, current speaker endorsement and proposition
   stance. A rejected supporting quotation remains a supporting proposition
   with rejected endorsement inside a refuting comment.

The main post is also extracted. Questions, reactions, instructions and insults
alone do not create substantive claims. Irrelevant opinions and facts can still
be retained as source-owned propositions. Content flags do not establish factual
eligibility or truth. Inflammatory rationale uses a reason category and exact
whole-source span, explicitly marked coarse; precise offending-span evaluation
is not implemented.

## Bounds and uncertainty

Experimental limits: four comments, six propositions per source, 240 source tokens
per item and 600 across the discussion. These are implementation bounds, not
validated product capacity. Inputs beyond them are rejected before provider calls;
a model-selected proposition overflow preserves the source with a partial result.

One discussion shares a 180-second provider session, 16-call ceiling and 350,000
serialized request-byte ceiling. The 100,000 reported-token limit stops further
processing after a response crosses it; it is not a strict provider billing cap.
The existing API client additionally limits response bytes, enforces model identity
and validates choice probabilities. There are no automatic retries.

Choices below 0.65 are retained as tentative and make the source partial. This
threshold follows the existing extraction convention; it has not been calibrated
for discussion classification. Explicit `unclear`, invalid spans and overflow
remain visible. A partial interpretation must not be silently routed as certain.
Provider failures are error receipts; recorded intermediate calls remain available,
but the failed discussion has no completed output and stays in all denominators.

## Scoring and monitoring

- Comment dimensions: selected-label exact matches for stance, relevance,
  multi-label content set and inflammatory Boolean, plus confusion counts.
- Content flags: aggregate true/false positives and false negatives.
- Claims: one-to-one source-local exact text matching, normalizing only the
  predeclared enclosing/final punctuation. Report expected, missing and extra
  mentions separately. No semantic paraphrase credit is inferred.
- Attribution, attributed source, endorsement and claim stance: correctly
  matched fields divided by **all expected claims**, including missing ones;
  also expose the aligned denominator.
- Complete-and-correct: exact selected labels/claims, valid structure and no
  partial/uncertain status. A correct `unclear` label is appropriate abstention,
  not evidence of an operationally complete factual interpretation.
- Operations: source availability, partial/missing counts, receipt/structure
  errors, calls, token usage, discussion latency and hashed provider receipts.

These metrics are offline experiment observations, not deployed production
monitoring or alerts. Model probabilities are selection scores, not calibrated
truth probabilities. Structural validity does not prove semantic attribution.

## Evidence handling

`dataset-manifest.json` pins labels before inference. A fresh output directory
stores source/lock snapshots and hashes, sanitized provider requests/responses,
per-discussion receipts, scores, summary and an evidence manifest. Only synthetic
source text is recorded here; credentials are never stored. An existing output
directory is rejected. Preserve initial mistakes; any later prompt variant gets
a new protocol version and run directory, with the original labels unchanged.

After this first run, review attribution failures and annotation ambiguities,
agree development acceptance criteria, and prepare independently reviewed threads
before promotion into contracts and production orchestration.
