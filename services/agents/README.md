# Report agents

The implemented Support, Oppose and Arbiter roles live in the
[API discussion package](../api/src/antagonist_api/discussion/), using the durable
worker, shared factual receipts and bounded generation context. Start with the
[Discussion flow](../../docs/architecture/discussion-verification-flow.md) and
[current system overview](../../docs/architecture/system-overview.md).

This directory's earlier Python files contained comments only and had no code
consumers. They were removed during v1 consolidation. The original proposal and
authorship remain in the [research archive](../../archive/README.md).
This pointer does not imply a separate agent service is deployed.
