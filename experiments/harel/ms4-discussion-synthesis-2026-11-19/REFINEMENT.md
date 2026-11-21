# Refinement after real generation trials

The smaller 7B candidate was faster but its first scenario outputs repeatedly
mischaracterized unresolved commenter numbers as checked data and labeled a
descriptive target normative. Those outputs are rejected and preserved in
reports-03, including source-order validation failures. No accurate-generator
claim is made for that candidate. The following trial returns to the general
14B instruction model; a model trained for code is not automatically adequate
for evidence-grounded discussion reasoning.

Contract **discussion-report-v2** separates semantic identity from presentation
order. It requires exactly one contribution for every supplied source ID, with
the same strict status, ownership, reference, literal-number and target checks.
Each contribution is validated against its own source ID. The renderer restores
input order by an ID lookup. Duplicate/missing/unknown sources still fail. This
is an explicit new contract, not retroactive acceptance or rewriting of v1 raw
outputs; no semantic criticism is resolved merely by accepting a different order.

Prompt v3 provides a derived list of actual numerical-result references and
explicitly distinguishes them from participant assertions. This list comes from
the same immutable record, not authored evaluation labels or chat illustrations.
It clarifies target-kind definitions and avoids ambiguous refutation language in
unresolved source rows. Both sides still receive identical underlying evidence.

The first 14B full response used only 2,646 prompt tokens and 1,195 output tokens,
but a deliberately conservative byte bound allocated a 32K context and caused
large CPU-resident buffers. The next transport can first measure the exact SAME
messages/model/grammar with one bounded output token at a context proven large
enough by the byte bound. It then allocates the smallest context fitting the
measured prompt, output cap and reserve, and checks the full response's prompt
count matches. Both requests, timings and token usage are retained. The one-token
probe is tokenization/performance evidence, never a successful generated report.

No inputs, API results, missing dates, generic-price grounding gaps or normative
targets are changed. These remain three development examples; semantic and user
review remain separate from the structural validators.
