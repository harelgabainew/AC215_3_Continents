# Phase 7 — first latency improvement and remaining blocker

December 1, 2026. Phase 6 was published as `06bcd20` to
`feat/ms4-frontend-cleanup`; its complete GitHub Tests and reranker-environment
workflows passed. Phase 7 changes described here are implemented and running
locally, **not yet committed or pushed**. Full Phase 7 acceptance remains open.

## What changed

The local Discussion worker previously slept one second after every pass, even
when its next stage was ready. A five-source run has 14 stages and incurred 13
seconds of intervening waits. It now immediately makes another bounded pass after
progress. Each pass still offers one stage to each eligible job. Idle/store-error
passes retain the one-second wait; leases, cancellation, user review and provider
accounting are unchanged. This does not change hosted Cloud Tasks dispatch.

The local Claim worker likewise scans immediately at startup and between ready
transitions, including recovery preparation followed by numerical execution.
It retains its two-second idle wait. A request arriving while the worker is idle
can still wait up to that interval. No hidden assessment or recovery is started.

Claim workers now emit `claim_stage_started` and `claim_stage_finished` with
session ID, revision, work, duration, status and cumulative usage, complementing
the existing Discussion/ERE logs. Submitted text is not logged. The frontend,
navigation, public contracts, prompts, factual logic, limits and model parameters
are unchanged. Docker/Pulumi need no new settings or dependencies; API and workers
use the same rebuilt runtime image.

## Measurement and scope

The driver uses actual API routes (in-process HTTP), durable SQLite repositories,
stage leases and workers. It compares the polling policy at `06bcd20` with the new
policy. It does not launch the browser or hosted Cloud Tasks. Imports/configuration
initialization precede the timer; service cold-start time and browser polling are
unmeasured. Initial admission has no competing job. An explicit scripted Continue
action has zero user think time; live clarification/recovery is not attempted.

First, identical recorded Phase 6 source/role outcomes isolate polling overhead.
Then the declared four-session batch repeats the same PCE/INDPRO Claim and
five-source Discussion with real Jev, RAG, FRED, ERE and Vertex providers. There
is one live observation per variant, not a latency distribution or speed SLA.
Evidence and reproduction details are in [the evidence index](../evidence/phase7-2026-12-01/README.md).

| Recorded-outcome measurement | Before | After |
| --- | ---: | ---: |
| Five-source Discussion, through roles | 14.45s | 1.58s |
| First Discussion evidence available through API | 1.23s | 0.24s |
| Claim evidence, queued before initial scan | 2.13s | 0.09s |

The recorded comparisons have identical result hashes and identical synthetic
usage receipts. Every Discussion stage completed, including all roles. These
numbers deliberately exclude live inference and cannot describe user-facing
model latency. An initial harness attempt was rejected due to replaying bound
mentions before analysis, disabled case-report assembly and a public/private
usage-field mismatch; it is not included as a valid timing result. The corrected
harness checks stage completion and exact result/usage equality.

| Real-provider measurement | Before | After |
| --- | ---: | ---: |
| Discussion terminal **partial** result | 60.00s | 48.24s |
| First Discussion evidence available | 12.87s | 12.72s |
| Claim evidence available | 11.43s | 10.17s |
| Claim including completed assessment | 33.36s | 40.69s |

The Claim's final assessment became slower in this sample: its Vertex call rose
from 19.72s to 30.40s. Removing worker waits cannot eliminate provider variation.
Do not claim the entire product is faster, or that a partial Discussion is a
successful complete task.

| Discussion component | Before | After | Interpretation |
| --- | ---: | ---: | --- |
| Forced inter-stage polling waits | 13.00s | 0s | Removed by this change |
| 64 actual Jev calls | 18.32s | 17.27s | No call-count reduction |
| Eight retrieval calls | 1.08s | 1.15s | Real local RAG, shadow reranker |
| 14 API FRED observation requests | 11.43s | 13.86s | Does not include internal ERE acquisition |
| Three ERE requests | 3.50s | 3.49s | Includes service fitting/acquisition time |
| Supporting report attempt | 0.80s | 0.62s | Rejected by job budget before inference |

Remaining elapsed time includes classification/schema work, transaction and API
projection costs, and driver instrumentation. Per-source/stage durations are in
each summary JSON. No cache, source reuse or concurrency optimization is claimed.

## Blocker exposed by the durable live run

Both variants consume about 241,000 input tokens against the existing **250,000
per-Discussion input-token limit**. The next reservation cannot fit. Consequently:

- The post, identical supporting source and joint-premise source retain seven
  supported factual checks in total.
- Source C's verification fails with `BUDGET_EXHAUSTED`; its purported increase
  therefore never reaches the numerical checker in this durable run.
- The supporting case is unavailable for the same budget reason. The empty
  opposing case completes deterministically; the arbiter reports `case_unavailable`.
- All factual source classifications are partial; the opinion's asserted mention
  remains unmatched to a numerical statement. These are existing classification
  limitations, separate from polling and numerical truth.

This is **not** the local daily submission limit, Cloud IAM or a Vertex capacity
response. The Phase 6 domain-stage diagnostic did not enforce this durable parent
allowance, so its completed domain checks did not demonstrate that this full
five-source job could finish through production accounting. That limitation is
now recorded explicitly. Current input limits have not been silently raised.

The live factual comparison preserves the actual verified series/checks,
observation values/vintages, calculations and verdicts. Only observation
`acquired_at` is omitted from numerical equality; full original receipts remain.
Different analysis IDs/timestamps and generated prose are not asserted identical.
Classification uncertainties vary for sources B and D; D changes from complete
to partial classification while remaining neutral. No semantic improvement or
zero model-output variability is claimed. See
[the explicit comparison](../evidence/phase7-2026-12-01/factual-comparison.json).

**Next Phase 7 task:** reconcile the bounded input envelope for multi-source
verification and final report reservations, using these measured receipts. Keep
per-call/context limits, daily controls for ordinary users, cumulative accounting,
uncertain reservations and existing completed evidence. Do not reset saved jobs
or indiscriminately remove budgets. Test admission, reservation contention and
report capacity, then rerun this exact Discussion under a newly declared bounded
validation batch. Only then decide whether parallel independent work is warranted.

## Verification, usage and local handoff

- **5,494 API tests passed**, including the new worker-loop and timing tests;
  the focused recovery/worker/repository run passed 126 tests.
- Idle, held-lease, waiting, cancellation and failure states still stop progress.
  Claim recovery runs only the changed predicate and retains the unaffected fact;
  service order remains fair across admitted sessions.
- Ruff, test-lane assignment, whitespace and isolated-candidate data integrity
  checks passed (6,701 inventoried data/evidence/pointer files). Publication scope
  is recorded in [PHASE7_PUBLICATION_FILES.txt](../PHASE7_PUBLICATION_FILES.txt);
  historical local experiment/audit extras remain excluded. No frontend or contract
  changes require a new generated schema or dependency update. Phase 6's exact-SHA
  CI separately passed browser, production HTTP, security, coverage and Pulumi gates.
- The production runtime image rebuilt successfully. The first attempt hit a
  transient Docker registry DNS lookup failure; the unchanged retry passed.
- API and both workers were updated together at an inactive boundary. Health and
  local HTTP checks passed at http://127.0.0.1:5175. The Claim polling worker has no
  HTTP healthcheck, by design; its running process and source hash were verified.
- All **49 saved sessions** remain byte-for-byte unchanged. At the upgrade
  boundary there were no active jobs and no compatible unfinished Claim reviews;
  historical records retain their existing implementation compatibility rules.
- Four analysis sessions used **150 Jev calls**. Two Claim assessments reached
  Vertex successfully; two Discussion report attempts were rejected before
  inference. Conservative operator reservations for those rejected attempts were
  retained. Cumulative Vertex accounting is **$1.954713 of $5**, including all
  earlier phases; this is not final billing or Jev pricing. No account was switched.

No cloud deployment, main merge, scheduler redesign or new parallelism occurred.
Phase 7 is a measured local improvement with a concrete remaining blocker, not a
claim of full workflow acceptance.
