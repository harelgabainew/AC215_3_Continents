# Discussion extraction, deduplication, evidence relationships

> **Single-person extraction implemented; multi-person discussion deferred** · Tracker: FUT-002 · Shared owners: Harel and Martin

Atomic claims retain source spans; deduplication preserves every mention and
attribution; failures remain attributable to a claim or stage (REQ-IN-005,
REQ-EVD-002). MS2-031 was an optional precursor, not an implemented extractor.

Harel's [November 4 MS3 plan](../../milestones/ms3/PLAN_ms3_v2.md#5-argument-extraction-and-bounded-reasoning)
makes bounded argument extraction required. It specifies exact source-text spans,
semantic validation, partial coverage, stable links, bounded inference and a
[separate evaluation suite](../../milestones/ms3/PLAN_ms3_v2.md#9-synthetic-argument-data-and-extraction-evaluation).
The [implemented argument flow](../argument-verification-flow.md) now extracts
zero-to-six statements, source spans, context and asserted links through Jev,
compiles eligible per-claim checks, and preserves independent results and factual
gates. It runs under `input_type: single_claim`, following Harel's clarification
that one person's argument belongs in that mode.

Multi-person discussion modules remain placeholders, the discussion API returns
501, and the browser discussion stays a demo. Cross-person deduplication and
attribution are not established by single-person extraction. Fresh independent
semantic acceptance and causal/logical assessment remain open; implemented code
does not imply agreement or sign-off from Martin/Pam.
