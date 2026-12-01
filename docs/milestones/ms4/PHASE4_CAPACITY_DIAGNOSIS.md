# Local Discussion capacity diagnosis

Observed November 30, 2026, through the local frontend's actual Nginx/API route.
This is not an inspection of deployed Google Cloud permissions.

`POST http://127.0.0.1:5175/api/v1/discussions` returned HTTP 429,
`DISCUSSION_CAPACITY`, with `Retry-After: 30`. The persisted admission state had
**zero active jobs** but **25 submissions against the normal daily maximum of 20**.
Admission rejected the request before job creation, dispatch or provider calls.
No new Jev, FRED or Vertex call was made by the diagnosis.

The same shared local ledger also contained **49 generation calls** against the
normal 30/day ceiling, and **336,505 output tokens** against 200,000/day. Input
tokens were 1,317,235 of 1,500,000. Earlier bounded validation usage is preserved;
ordinary limits apply again outside those allowances. Daily admission and provider
reservations are separate gates, so increasing only the submission limit would
still leave generation/token work blocked.

## Defect and correction

The backend combined concurrent capacity and daily admission into one code. The
frontend ignored the response's error code and displayed "Discussion capacity is
busy" for every HTTP 429, even Claim preparation failures. The API always suggested
30 seconds, and the frontend capped longer retry hints at one minute.

The correction distinguishes daily allowance, owner/open-job limits and occupied
slots. Daily admission now returns `DISCUSSION_DAILY_LIMIT` with the interval to
00:00 UTC. The frontend maps known codes to specific safe messages and retains
retry intervals up to one day. Unknown rate limits stay generic; raw error payloads
are never displayed. Limits, usage, old receipts and cost reservations are unchanged.

Focused offline tests cover both Discussion versions, rejection without usage
mutation, retry before midnight, natural UTC rollover, owner/global capacity and
frontend known/unknown/malformed errors. The real local request reproduces only
admission; it does not establish provider health or successful end-to-end analysis.

## Harel's subsequent decision: remove the local daily ceiling

Harel explicitly requested removing the submission limit for himself and testing
it. Added `LOCAL_UNLIMITED_DAILY_USAGE`, default false, enabled in his ignored
local `.env`. The API and both workers receive the same setting.

For the configured local development identity, Claim and Discussion bypass ordinary
daily submission and aggregate provider/token ceilings; Claim also bypasses the
16 retained sessions per owner restriction. This avoids simply replacing the
submission error with a provider-budget error on the first call. Counters, saved
results and unknown reservations continue accumulating. Other identities retain
normal limits. The setting requires local SQLite plus a development identity and
is rejected with Cloud Run/Functions or Firestore configuration.

Per-analysis call/token limits, concurrent-work limits, deadlines and the global
stored-session safety bound remain. Explicitly installed finite validation
policies take precedence. This does not change provider-owned quotas or grant
Google permissions, and no cloud setting/deployment is changed.

The former two-session manual-review proposal was never activated and is now
superseded for regular local manual use. Its historical $5 evaluation ledger is
not a billing cap for ordinary development requests; that ledger is unchanged.

## Verification after enabling the local setting

- Full locked API environment: **5,433 tests passed**. Focused tests include
  22 consecutive submissions past an already-exhausted counter, preserved usage,
  provider reservations above daily totals, retained per-analysis/concurrency
  bounds, other-user limits, cloud rejection and finite-policy precedence.
- Pinned Node 22 container: full frontend contract/format/lint/type/test/build
  gate passed, including **180 tests**. A separate host Node 24 run hit a native
  Node assertion; the pinned project environment passed.
- Rebuilt local API/web and restarted API plus both workers. The exemption is
  true for `local-user` in all three, with matching preparation fingerprints.
  The Claim worker has no configured healthcheck; actual processing below
  verifies it was running. API, Discussion worker and web healthchecks passed.
- Through the actual `127.0.0.1:5175/api/v1/` proxy, both Claim and Discussion
  accepted the same dated UNRATE assertion with HTTP 202 above the old daily cap.
  Claim session `b7341309a612bcc47a61b563f313576b` completed with a SUPPORTED
  numerical receipt. Discussion `af89dc5420fb44fbf80468c8e3fda03c` completed all
  four facts-only processing stages and ended partial, without a capacity or
  provider-budget error. Raw smoke receipts remain in ignored local
  `artifacts/local-unlimited-smoke.json`.
- The Discussion partial result exposed a separate existing grounding/binding
  limitation: the classifier span ended before the final period (end 57), while
  the prepared predicate included it (end 58). The mention remained unmatched,
  withholding the numerical result despite ready preparation. This limit fix
  does not change source-binding rules or claim that Discussion quality is fixed.

No automated Phase 4 comparison batch or cloud deployment ran. These two manual
smoke cases verify the authorized limit change and expose the remaining quality
limitation; they are not a general acceptance benchmark.
