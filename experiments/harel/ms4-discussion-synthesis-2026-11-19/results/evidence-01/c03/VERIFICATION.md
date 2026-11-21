# Discussion verification: SYNTH-003

Experimental local composition of single-person API requests. Stance is about the post; factual truth is about the individual claim.

| Source / author | Comment stance | Mention / content stance | Factual verdict | Status |
|---|---|---|---|---|
| post / Post author | supports | post:C1: The government should prioritize reducing unemployment over controlling prices (supports) | none | unresolved_exact_span_mismatch; classifier partial — review flags retained |
| c1 / Participant A | supports | c1:C1: Helping people find work should come first (supports) | none | bound: skipped — Only asserted historical numerical claims outside OR alternatives can use the factual verifier.; classifier partial — review flags retained |
| c2 / Participant B | refutes | c2:C1: Protecting purchasing power matters more (refutes) | none | bound: skipped — Only asserted historical numerical claims outside OR alternatives can use the factual verifier.; classifier partial — review flags retained |
| c3 / Participant C | refutes | c3:C1: Prices rose more than 2% from May to June 2020 (neutral) | none | bound: needs_clarification — The claim could not be safely grounded (no_schema). Clarify its measure, dates or calculation.; classifier partial — review flags retained |
| c3 / Participant C | refutes | c3:C2: inflation must come first (refutes) | none | bound: skipped — Only asserted historical numerical claims outside OR alternatives can use the factual verifier.; classifier partial — review flags retained |
| c4 / Participant D | neutral | c4:C1: It depends on how severe each problem is (neutral) | none | unresolved_exact_span_mismatch; classifier partial — review flags retained |

## Separate relationship context

| Source | Link | Binding | Factual gate | ERE |
|---|---|---|---|---|
| post | L1 | held_unbound_required_statement | none | withheld |
| c3 | L1 | bound | unsupported | unsupported |

ERE is frozen in-sample predictor-selection context. It does not prove causation or change any factual verdict.
Author labels are supplied metadata. Exact span mismatches, reported quotes and uncertain ownership receive no speaker verdict.
Full source responses may include additional statements; see engine_only_statements in the JSON. Repeated claims are not independent corroboration.
