# Compatibility envelope

See [Compatibility and provenance](current-technical-architecture.md#8-compatibility-and-provenance)
for the implemented catalog, index, encoder, chunking, artifact and observation
checks, and which identifiers are available in each response.

The [health/readiness section](current-technical-architecture.md#health-is-different-from-readiness)
explains what each probe establishes. The
[recorded integration evidence](../milestones/ms2/evidence/chunked-retrieval-live.json)
identifies the catalog fingerprint, document policy and collection used in the
October 16 run. A response alone is not a complete frozen replay bundle.

The browser additionally checks generated transport types against the exported
schemas, then validates network fields and evidence references at runtime.
See [contracts](../../packages/contracts/README.md) for the coordinated update commands.

Shared workstream: Martin, Harel and Pam. Broader reproducibility acceptance
remains separate from these implemented compatibility checks.
