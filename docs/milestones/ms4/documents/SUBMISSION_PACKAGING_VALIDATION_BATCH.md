# Submission packaging validation — December 1, 2026

Harel authorized the readiness fixes and submission packaging, then specified
the original MS3 presentation design. This small check verifies the corrected
full local startup path; it does not reopen a completed release batch.

- Use a separate checkout, project name, ports and fresh volumes. Copy only the
  documented credentials and unchanged released model. Preserve existing user
  jobs, counters, volumes and experiments.
- Run the documented `just ms4-up` recipe, with only port/project isolation for
  the test. Check all service states, readiness/capability contracts and actual
  shadow-model availability.
- Submit exactly one PCE/INDPRO Claim and one existing five-source Discussion
  through the container HTTP API. Request Claim assessment and continue the
  Discussion to reports without an invented clarification or recovery answer.
  No full-session retries. Stop at 120 Jev calls or 15 minutes per workflow.
- Preserve the original populated Vertex validation ledger and its cumulative
  $5 cap. Its starting accounting is $2.095208. Reserve the conservative maximum
  for both configured jobs before submitting: 19 generation calls (8 Claim and
  11 Discussion), each at most 131,072 input and 8,192 output tokens. Four report
  calls are expected; the larger reservation covers the actual hard envelopes.
  Reconcile measured calls; uncertain/failed calls retain their reservation.
- Capture final results and browser rendering, including partial/failure states.
  This is fresh-container operational verification, not independent semantic
  evaluation. Use prior release evidence for cloud behavior, since this packaging
  pass changes no deployed runtime code or Pulumi resources.
