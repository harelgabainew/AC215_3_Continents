# Phase 6 bounded validation

December 1. Authorized by Harel's Phase 6 end-to-end implementation request. No
cloud deployment or increase to the existing cumulative $5 Vertex cap.

- Three direct real-FRED ERE fits: PCE -> INDPRO, CPIAUCSL -> UNRATE and jointly
  PCE + UNRATE -> INDPRO. Keep every result, including refusals.
- Freeze 24 metadata retrieval cases before scoring. Replay identical candidate
  pools through off/shadow/active with the actual pinned checkpoint. Development
  and reserved partitions are purpose-written diagnostics, not independent acceptance.
- At most six end-to-end Jev sessions: PCE Claim, multi-premise Claim, equivalent
  Discussion source, false-premise Discussion, and a paired off/active grounding
  comparison from the frozen metadata cases. No automatic repeat after failure.
- At most eight report-generation calls (two Claim assessments and two sets of
  three Discussion roles), through the existing persisted Vertex dollar ledger.
  Preserve all prior usage. Jev uses its separately configured account and has no
  pricing estimate in that Vertex ledger; retain actual provider usage receipts.
- No paid call without usable credentials and remaining cumulative allowance.
  Authentication failure is a recorded blocker, not authorization to switch accounts.
- Do not alter Harel's local sessions. Isolate validation state and retain request,
  configuration, model, response, numerical report and timing evidence.

Success requires factual results to survive ERE/reranker failure; source ownership,
legacy readers and the approved evidence-first workflow must stay intact. Changed
ranking alone is not improved factual accuracy. Record missing candidates and
provider variability separately.

Before the corrected PCE run: consolidate the equivalent source, joint-premise
source and false-premise source into one five-source Discussion. This leaves room
within the same six-session ceiling for one explicit rerun of the PCE case after
the unused-marker bug fix, retaining its original failed outcome. No automatic
retries. The cumulative operator ceiling remains 192 Jev calls and eight Vertex
report calls; no increase to the $5 persisted Vertex ceiling.
