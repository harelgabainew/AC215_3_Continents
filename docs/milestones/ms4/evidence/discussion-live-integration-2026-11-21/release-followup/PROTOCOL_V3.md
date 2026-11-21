# Numerical-display and generation-cap correction

November 21, 2026. Recorded after the first prompt-5 example and before prompt-6
calls. The changed example reached two supported factual checks, a passed gate
and completed ERE. Its supporting report was rejected for displaying the cited
calculation 0.48475 as 0.48 without an explicit approximation word. Its opposing
report hit the 4,096-token output cap (including reasoning). Arbiter generation
was consequently withheld. Preserve that attempt and its charged usage.

The next candidate allows a standard two-decimal display of a cited calculation
result, without changing full-precision stored evidence or deterministic verdicts.
Wrong rounding, unsupported new numbers and falsely exact rounded assertions must
remain rejected. Add the typed asserted relationship/inference kind to generation
context so an unspecified inference is not silently paraphrased as causation.
These are specific corrections, not removal of factual or citation safeguards.

Use an explicit **8,192-token generation output cap**, including reasoning, for
this validation and the tested local configuration. Keep the 32,768-token per-job
cap and all source/context/call limits. The provider reservation and US$5 ledger
must use the actual larger output cap. Document any production configuration
change explicitly; existing defaults are not retroactively described as 8,192.

The same five [v2 inputs](cases-v2.json) remain fixed. No automatic retries. At
this point the original database contains 15 jobs, no active jobs, 568 Jev calls,
32 FRED requests, 38 generation calls, 1,576,136 input tokens and 245,913 output
tokens. Accounted Vertex validation is US$0.585963 of the original US$5 cap.
The next audited continuation permits five jobs: total daily ceilings of 20 jobs,
53 generation calls, 2,826,136 input tokens and 409,753 output tokens; Jev/FRED and
per-job limits are unchanged. Preserve both earlier policy definitions in history
and require the exact previous policy hash/current counters. Do not reset usage.

Repeat the actual Load example submission, then the descriptive, mixed, normative
and positive-ERE regressions. Review actual published reports separately from
structural acceptance. All earlier attempts remain in the denominator, including
withheld/truncated outputs; no held-out or independent human acceptance is claimed.
