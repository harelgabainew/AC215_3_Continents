# Jev regression recordings

`recordings.json.gz` preserves actual Jev 1.14.0 graph responses from the selected
refined experiment and the targeted two-stage grounding responses, recorded
November 4, 2026. It includes one/two/three/six statements, overflow, no claims,
negation, OR/conditional relationships, shared context and a known abstention.
These are regression replays, not an independently held-out accuracy estimate.
The `EDGE-047` source recording predates the November 19 `last month` candidate.
Its archival end-to-end test explicitly pins literal-only date choices so the
original questions and answers still match exactly. It does not test current
relative-date behavior. `test_jev_relative_month.py` tests the active decoder and
compiler, including continued abstention for the unsupported second operand
`the month before`; the new live integration receipt is separate evidence.
`fred.json.gz` contains sanitized HTTP observations from the November 4 live
handoff experiment. Tests never refresh these recordings or use them at runtime.

`ms4-evaluator-response.json` is a byte copy of the November 11 cloud
`analyze-response.json` receipt, used only to test the offline MS4 evaluator
scoring logic. It is not a new request, a new label, or a production fallback.

`ms4-ere-response.json` contains the unchanged JSON response for
`ERE-RECEIPT-001` from the November 19 baseline report at
`docs/milestones/ms4/evidence/jev-baseline-2026-11-19/report.json`.
Analysis ID: `1ae829e9-13b0-418a-94cd-aa3ed3979f3d`.
Fixture SHA-256: `7ff8bb87df213b0ef3bac3ac0a2f119d9d2518439e244f24743edbe0d5c236f4`.
This extracted response tests arithmetic and malformed-response detection offline;
it is not independently annotated truth or a new provider call.
