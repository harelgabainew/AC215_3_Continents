# Pre-merge audit evidence — December 1, 2026

See the [audit findings](../../documents/MERGE_READINESS_AUDIT.md) and
[change summary](../../documents/CHANGE_SUMMARY.md). No push, merge or deployment.

This record concerns `origin/main` **e72a3be** versus branch **06bcd20** plus the
local Phase 7 candidate, captured before the documentation relocation. It does
not label older deployed cloud revisions as the new release.

- [Validation results and exact commands](validation-summary.json)
- [Captured production source identities](candidate-source-identity.json)
- [Security findings by image, severity and package](security-findings.json)
- [Live local API/RAG/ERE checks](live-services.json)
- [Targeted negative probes: timeout, storage, aggregation and evidence loss](targeted-probes.json)
- [Deployed service identities, selected flags and health](cloud-readonly.json)
- [Combined backend coverage denominator](coverage-summary.json)
- [Repeated actual-weight diagnostic summary](reranker-summary.json)
- [Main compatibility failures and explanations](main-compatibility-results.txt)
- [Documentation relocation map](documentation-relocations.json)
- [Final path and mutation checks](final-integrity.json)

Raw logs, scan output, original documentation backups, source hashes and the main
diff are retained locally in `artifacts/merge-audit-2026-12-01/`. That directory is
ignored and is not part of the publication selection. The portable summary names
each log and its SHA-256 so a local reviewer can match it to the recorded result.

Tests used locked Docker environments. Frontend browser and Nginx integration
checks use controlled providers; the real-weight and real-service probes are
identified separately. The seven old-test compatibility failures remain failures
in their raw run. Wrong-path/wrong-format audit attempts, skipped opt-in checks,
scanner failures and the corrected invocations are recorded rather than hidden.

The existing same-candidate paid-provider evidence is in
[Phase 7](../phase7-2026-12-01/README.md). This audit did not make new Jev/Vertex
calls or extend/reset the provider budget. Fresh ERE probes used the configured
FRED client and returned both a real fit and a missing-data refusal.

The full infrastructure run was slow on the Windows bind mount. API, RAG and data
completed there; auth, ERE, web and CI completed from a Linux temporary copy in
the same Node 22 container, each with its own `npm ci` lockfile installation.
After all seven suites passed, the redundant bind-mounted continuation was stopped.
The isolated HTTP test project was also stopped; the user's local app stayed up.
