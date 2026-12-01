# December 1 release evidence

These receipts follow the [pre-merge audit](../merge-audit-2026-12-01/README.md).
They record the corrected local candidate, merged commits, Pulumi deployments and
real hosted checks. No fixture result is described as hosted acceptance.

- [Local validation](local-validation.json): complete test lanes, coverage and
  Pulumi preview summaries. The raw logs are hashed and retained locally.
- [Real-provider outcomes](local-provider-summary.json): corrected Claim,
  five-source Discussion, rejected/unavailable portions and preserved spending.
- [Security summary](security-summary.json): full HIGH/CRITICAL lists, including
  advisories without a published fix. The web image has zero such findings.
- [Cloud validation](cloud-validation-summary.json): exact CI/deployment identities,
  immutable images, actual Claim/Discussion outcomes, ERE and reranker logs,
  desktop/mobile checks, latency, spending and remaining limits.
- [Release record](../../documents/RELEASE_RECORD.md): fixes, limitations and rollout.

The first provider run caught double decoding of FRED gzip responses in the new
adapter. That failed attempt was preserved, fixed and regression-tested before
the corrected run. The corrected Discussion's partial result and rejected
arbiter wording remain failures in the record; neither was edited into a pass.
The original data/evaluation entries and prior audit receipts remain unchanged.

Raw cloud receipts, scans, correlated logs and screenshots are retained in the
ignored local `artifacts/release-2026-12-01/` directory. They include session/account
details and are not published wholesale. The cloud summary records their hashes.
Browser checks used the user's signed-in Firebase session in isolated Chromium,
real API responses and saved analyses; they did not simulate another Google login
or submit additional model work. The live hosted Discussion was **partial** because
classification remained uncertain, although all factual checks and three reports
finished. Four internal worker HTTP 503 responses were followed by successful
completion; their cause is not established by the bounded request logs.
