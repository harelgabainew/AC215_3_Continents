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

The optional RAG reranker validates all checkpoint file hashes, catalog identity,
encoder revision, document policy and inference settings before loading locally.
A failed artifact reports `/ready.reranker.available: false` without invalidating
a complete index. Active responses disclose fallback status and preserve order;
the API adds a warning. The API no longer loads selector/verdict artifacts.
The immutable checkpoint's original policy and runtime ordering policy have
separate identifiers. See [active validation](../milestones/ms2/reranker-active.md).

Contract 0.8.0 adds `verification_check`. The compositional verifier validates
its required observation set, units, dates, unique IDs and common acquisition/
realtime provenance; all alternative readings must agree. See the
[contract instructions](../../packages/contracts/README.md) and
[compositional verifier](../../services/api/src/antagonist_api/verification/compositional_verifier.py).

The [DVC index pointer](../../data/index-backup.dvc) identifies a restorable
metadata index, not a numerical-history snapshot for a live claim. Its
[restore evidence](../milestones/ms2/evidence/dvc-restore-2026-10-19.json) is dated.

The [MS3 argument/ERE compatibility design](../milestones/ms3/PLAN_ms3_v2.md#6-contracts-and-api-integration)
is proposed, not implemented; its new artifact/provenance fields must ship with
producer/consumer validation. Shared workstream: Martin, Harel and Pam. Broader
reproducibility acceptance remains separate from current compatibility checks.
