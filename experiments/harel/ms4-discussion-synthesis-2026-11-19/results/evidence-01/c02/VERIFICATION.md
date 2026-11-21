# Discussion verification: SYNTH-002

Experimental local composition of single-person API requests. Stance is about the post; factual truth is about the individual claim.

| Source / author | Comment stance | Mention / content stance | Factual verdict | Status |
|---|---|---|---|---|
| post / Post author | supports | post:C1: Unemployment fell (supports) | none | bound: needs_clarification — The claim could not be safely grounded (no_schema). Clarify its measure, dates or calculation.; classifier partial — review flags retained |
| post / Post author | supports | post:C2: the employment problem was solved (supports) | none | bound: skipped — Only asserted historical numerical claims outside OR alternatives can use the factual verifier.; classifier partial — review flags retained |
| c1 / Participant A | supports | c1:C1: It fell from 13.2% to 11% (supports) | none | bound: needs_clarification — The claim could not be safely grounded (no_schema). Clarify its measure, dates or calculation.; classifier partial — review flags retained |
| c1 / Participant A | supports | c1:C2: That is an improvement (mixed) | none | bound: skipped — Only asserted historical numerical claims outside OR alternatives can use the factual verifier.; classifier partial — review flags retained |
| c2 / Participant B | refutes | c2:C1: An unemployment rate of 11% is still unacceptable (refutes) | none | bound: skipped — Only asserted historical numerical claims outside OR alternatives can use the factual verifier.; classifier partial — review flags retained |
| c3 / Participant C | refutes | c3:C1: My workplace was still laying people off (refutes) | none | bound: needs_clarification — The claim could not be safely grounded (no_schema). Clarify its measure, dates or calculation.; classifier partial — review flags retained |
| c4 / Participant D | supports | No extracted proposition | none | No assertion routed |

## Separate relationship context

| Source | Link | Binding | Factual gate | ERE |
|---|---|---|---|---|
| post | L1 | bound | unsupported | unsupported |
| c1 | L1 | bound | unsupported | unsupported |

ERE is frozen in-sample predictor-selection context. It does not prove causation or change any factual verdict.
Author labels are supplied metadata. Exact span mismatches, reported quotes and uncertain ownership receive no speaker verdict.
Full source responses may include additional statements; see engine_only_statements in the JSON. Repeated claims are not independent corroboration.
