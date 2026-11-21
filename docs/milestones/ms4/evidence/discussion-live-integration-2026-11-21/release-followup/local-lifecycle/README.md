# Actual local cancellation and restart check

November 21, 2026, before the follow-up prompt/UI build. These receipts use the
running local Compose API/worker and its existing SQLite volume. They are not
hosted Firestore/Cloud Tasks or final-candidate acceptance evidence.

The admission ledger had no active jobs before the check. The worker was briefly
paused, a new cancellation-only request was submitted through Nginx, then cancelled
before any stage started. Repeating the same idempotency key/input returned the
same cancelled job. The worker was resumed in a `finally` block. All eight stage
attempt counts remained zero; this request made no provider calls.

The API process was restarted without changing or deleting its volume. A new HTTP
read returned the same cancelled job and unchanged input revision. The receipt
records image identity and different process start times. Existing user jobs and
their admission/provider counters were preserved.

- [Cancellation and idempotent repeat](cancellation.json).
- [Read after actual API restart](restart.json).

This demonstrates the tested local process-restart path only. It does not prove
worker recovery after an interrupted provider call, an in-flight cancellation,
hosted persistence, multi-owner authorization or cloud rollback.
