# Discussion verification handoff protocol

Recorded before this experiment's provider calls. All changes and new evidence
stay inside this folder. This composes local single-person API calls; the deployed
discussion endpoint, shared contracts, model weights and frontend are unchanged.

1. Freeze two authored development discussions (ten supplied sources), including
   dated numeric facts, opinion/emoji/quote/context controls and three ERE cases.
2. Run the unchanged experimental V3b classifier. Only input data enters requests.
   Author labels are supplied, not authenticated or generated personas.
3. A self-owned asserted mention with owner/endorsement selected probability at
   least 0.65 is a candidate for existing engine assessment. This threshold is a
   routing rule, not calibrated correctness. Stance uncertainty remains visible
   and does not decide truth. Content-type predictions do not suppress engine
   eligibility checks. Opinions can reach the API and receive no numeric result.
4. Route full source text through existing `/api/v1/analyze` as `single_claim` so
   within-source context and relationships survive. Do not concatenate speakers,
   insert dates, infer missing referents, or change strings. Reject outer padding.
   The engine may process quotations in a mixed source; only eligible exact-bound
   self assertions are accepted as that speaker's factual evidence.
5. Bind exact (source, start, end, text) to engine statements, then execution and
   result IDs. No fuzzy or ordinal fallback. Unmatched spans and engine-only
   statements remain explicit. IDs are scoped by case, source and analysis.
6. Produce a Markdown/terminal review table with comment stance, proposition
   stance, factual verdict and unresolved states separately. This is a report,
   not a new application UI. Repeat mentions do not multiply independent evidence.
7. For each routed source perform TWO fresh API requests with identical payload,
   alternating arm order across sources. Compare spans, check semantics, numerical
   observations (including acquisition vintage), calculation and verdict. Exclude
   request IDs and acquisition timestamps. Count matching abstentions separately
   from decisive factual parity. This measures wrapper preservation and repeated
   inference stability, not two different verification algorithms.
8. Attach only actual engine relationships whose required nodes all bind to
   eligible mentions from the same source. Existing gate/profile checks control
   ERE. Expect compatible completed, false-prerequisite blocked, and true but
   incompatible unsupported cases. Failed/uncertain extraction may block these
   goals: record it rather than altering source text, forcing a gate or retrying.
9. Audit decisive returned calculations using the maintained independent auditor.
   Score frozen expected spans/verdicts only after inference. Save raw requests,
   outputs, source snapshots, hashes, request IDs and correlated API/RAG/ERE logs.

Bounded execution: two discussions, at most 20 Jev calls / 180 seconds per
discussion, 700,000 request bytes and a 150,000 reported-token pre-call cap (one
response can cross it). At most 20 single-person API requests (ten sources x two),
each bounded by the existing API deadline and a 330-second client timeout. No
automatic retries; save dependency errors in the denominator. Existing API uses
its own budgets. The runner defaults to offline preflight; `--live` opts in.

Success means explicit identity-safe handoff evidence and an honest comparison;
it does not require erasing failures. No independent acceptance accuracy, causal
assessment, cloud execution, case-builder/arbiter implementation, training, or
production integration is claimed. ERE serves a frozen in-sample report.
