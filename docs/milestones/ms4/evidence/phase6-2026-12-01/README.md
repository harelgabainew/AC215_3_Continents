# Phase 6 evidence, December 1

Local diagnostics and existing-cloud inspection, not hosted Phase 6 acceptance
or independent evaluation. [Report](../../documents/PHASE6_IMPLEMENTATION_REPORT.md).

- [Numerical comparison](numerical-comparison/comparison.json) and [tolerances](numerical-comparison/protocol.json).
- [Real Claim](live-application/claim-pce-corrected.json) and [Discussion](live-application/discussion-combined.json).
- Final [Claim](agent-generation-final/claim-assessment.json), [support](agent-generation-final/support.json), [oppose](agent-generation-final/oppose.json), [arbiter](agent-generation-final/arbiter.json).
- [Reranker cases](reranker-cases.json), [measurements](reranker-measurements.json), paired [off](live-application/reranker-off-receipt.json) / [active](live-application/reranker-active.json) grounding.
- [Cloud revisions](cloud-services-current.json) and [usage](usage-summary.json).
- [Desktop](ere-model-desktop.png) / [mobile](ere-model-mobile.png) show the actual recorded result rendered in the built frontend, details expanded. Responses are intercepted for these captures; production-path tests separately use HTTP and controlled external providers.

[Manifest](manifest.json) identifies copies and operator logs. Raw histories,
pinned Martin snapshots, attempted prompts/outputs, provider usage, service logs,
build/test failures remain in ignored local artifacts/phase6/. No credentials
are in this directory.

[Running local images/settings](local-runtime.json), [actual shadow inference logs](local-reranker-events.json), [Claim capabilities](local-capabilities.json), [saved-session preservation](session-preservation.json) and [check summary](verification-summary.json).
