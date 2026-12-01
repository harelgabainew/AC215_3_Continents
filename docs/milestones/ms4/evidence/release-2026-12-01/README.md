# December 1 release evidence

These receipts follow the [pre-merge audit](../merge-audit-2026-12-01/README.md).
They record the corrected local candidate and will be supplemented with exact
CI/deployment identities after publication. No fixture result is described as
hosted acceptance.

- [Local validation](local-validation.json): complete test lanes, coverage and
  Pulumi preview summaries. The raw logs are hashed and retained locally.
- [Real-provider outcomes](local-provider-summary.json): corrected Claim,
  five-source Discussion, rejected/unavailable portions and preserved spending.
- [Security summary](security-summary.json): full HIGH/CRITICAL lists, including
  advisories without a published fix. The web image has zero such findings.
- [Release record](../../documents/RELEASE_RECORD.md): fixes, limitations and rollout.

The first provider run caught double decoding of FRED gzip responses in the new
adapter. That failed attempt was preserved, fixed and regression-tested before
the corrected run. The corrected Discussion's partial result and rejected
arbiter wording remain failures in the record; neither was edited into a pass.
The original data/evaluation entries and prior audit receipts remain unchanged.
