# Phase 5 agent input and authority review

December 1, 2026. Source review plus controlled traces; not an independent model
accuracy evaluation. Harel authorized end-to-end implementation and testing after
reviewing the revised Phase 5 plan. The implementation retains the proposed HTML
artifact for his subsequent review rather than blocking at the earlier checkpoints.

## What the original agents actually received

`discussion/generation.py:evidence_view` includes original sources, target,
classification, attributed mentions, bound statement executions, numerical receipts,
factual gates and attached ERE envelopes. Its citation registry is source-owned.
An unbound engine result is intentionally not an attributed numerical fact. The
earlier report prompt required every agent to summarize/assess every source, plus
global summaries and conclusions. Both case agents received identical evidence
without explicit primary-side assignments. This explains repetition and ambiguous
case ownership; merely shortening the frontend would not fix it.

## Revised boundary

| Input | Authority in the report |
| --- | --- |
| Submitted source / reviewer context | What was said, plus explicitly labelled clarification; not a verified fact |
| Jev stance/content/tone | Independent interpretations; inflammatory or opinion content stays on its expressed side |
| Prepared predicate | Proposed check/readiness and issue reasons; readiness is not factual support |
| Bound numerical receipt | Its exact source-local supported/refuted/insufficient-evidence outcome |
| Unbound engine result | A coverage gap; never borrowed as verified evidence for another source |
| Factual relationship gate | Whether required facts passed/failed/remain unresolved; not inference validity |
| ERE response | Recorded method/window/status/limitations; only completed attached context counts as available statistics |
| Computed case coverage | Backend counts and populations with stable IDs; not generated arithmetic |
| Supporting/opposing prose | Fallible case interpretation inspected by the arbiter, never new evidence |

Each case receives the common evidence plus explicit primary membership. Mixed
sources contribute only their source-owned assigned points. Neutral/uncertain or
unavailable classifications remain shared context. Source facts are not reassigned
when a premise fails. A side without an assigned position has a deterministic
no-clear-position report; no model is asked to invent an opposition.

The new packet adds preparation issues and withheld execution status/reasons.
It preserves attribution restrictions rather than copying uncitable observation
values into a narrative-friendly field. Computed comment counts exclude the main
post; factual counts refer to checks, not people. Mixed-side totals overlap and
must not be summed. Tone unknown is distinct from not flagged.

## Reproducible artifacts

Run `scripts/review_phase5_offline.py` with the component environment and repository
imports configured. It writes ten controlled traces under
[`evidence/phase5-2026-12-01/`](../evidence/phase5-2026-12-01) and the
[HTML review preview](../PHASE5_REPORT_PREVIEW.html). Each trace contains original
sources, computed coverage, old/new exact prompts and schemas. They contain no new
model outputs and are explicitly labelled controlled fixtures. The scenarios cover
partial evidence, inflammatory content on both sides, opinion with facts, mixed
points, unavailable classification, withheld binding, provider failure, inferred
topic, missing opposition and unavailable statistics.

The preview illustrates structure using labelled editorial text. Actual application
outputs are separately recorded by the live batch; they must not be confused with
that illustration. Existing quoted/rejected assertion, ownership and numerical
authority regression tests remain part of the full API suite. The new explicit
negation-reversal limitation test still demonstrates acceptance of a source
paraphrase that reverses meaning while keeping valid citations/numbers. It records
the audit gap, not semantic approval. No general semantic certifier was added.

## Real-provider findings and corrective work

The first batch completed Claim assessment, preserving its initial facts exactly.
Both Discussions had one rejected case, so their arbiters correctly remained
unavailable. The saved model output exposed two concrete issues:

1. The provider emitted multiple conclusion items despite a one-item array schema.
   The provider schema adapter deliberately omits some nested cardinality limits.
   The fix uses a single summary object and a single conclusion object in the
   generation schema; the persisted reader still uses its versioned narrative lists.
   No truncation or automatic repair/retry is added.
2. A rejected response translated an unspecified “therefore” inference into “led
   to” and an “asserted causal relationship.” Version 8 explicitly forbids this
   upgrade, and a narrow observable guard rejects it when the cited links do not
   identify a causal assertion. This is not a general semantic verifier.

Original attempts remain in `artifacts/phase5-live/`; corrected attempts use
`artifacts/phase5-live-corrected/`. Final results and limits are recorded in the
implementation report. Provider/schema acceptance, passing fixtures and factual
coverage still do not prove semantic correctness for arbitrary discussions.
