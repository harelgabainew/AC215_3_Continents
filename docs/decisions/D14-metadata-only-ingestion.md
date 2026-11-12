# D14 — Metadata-only ingestion; observations fetched from FRED at analysis time

**November 12 current-use note:** the separate
[ERE pilot](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) now freezes
seven numerical histories for offline selection, and the
[cloud pipeline record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
adds a GCS serving bundle and deployed ERE service. These are separate from
metadata ingestion and on-demand factual observation fetching; they do not
implement a historical as-of API or held-out forecasts. The November 4
reconciliation and original decision below retain their dates and scope.

**November 4 reconciliation — original storage wording partly superseded:**
[D16](D16-fred-1000-examples.md) adds the committed metadata snapshot;
[D19](D19-chunked-metadata-integration.md) versions complete chunk collections;
[the DVC pointer](../../data/index-backup.dvc) identifies an index backup with a
manifest. The Chroma-only/no-manifest/in-place-only statements below describe
this decision's original scope, not today's complete storage inventory.
Runtime observations remain fetched on demand. Nullable snapshot fields remain
in [contract 0.8.0](../../packages/contracts/README.md) for fixture compatibility;
the earlier removal proposal was not adopted as written.
The [MS3 numerical-history proposal](../milestones/ms3/PLAN_ms3_v2.md#8-ere-data-experiments-and-artifacts)
introduces frozen training/evaluation histories as separate planned work. It is
not an implemented observation store or a retroactive change to this decision.

| Field | Value |
|---|---|
| Decision ID | D14 |
| Date | 2026-10-14 |
| Status | Accepted by Martin on 2026-10-14 · **team confirmation pending**. |
| Participants | Martin (decided); Harel and Pam to confirm |

**Question:** Does the pipeline download, store, and version numeric observations, or only series metadata?

**Selected option:**

**Metadata only.** The pipeline acquires, cleans, embeds, and writes FRED **series metadata** straight into Chroma (title, notes, units, frequency, seasonal adjustment, etc.). It does **not** download or maintain a local observation store, and it keeps no raw files, normalized files, snapshots, or manifests: the Chroma index is the only stored data, updated in place by series ID. At analysis time, the API requests the exact observations a grounded claim needs directly from the FRED observations endpoint and records what FRED returned (series, dates, values, units, `realtime_start`/`realtime_end`, retrieval time).

Point-in-time (vintage) reconstruction is **out of scope**. Results reflect FRED's current published values at retrieval time. Claims about what was known on a past date (for example "the first estimate of Q2 GDP was…") are `not_verifiable` / abstain.

**Alternatives considered:** Downloading and versioning observation snapshots (previous plan: REQ-DAT-002/003, `snapshot` execution mode); maintaining an ALFRED-based point-in-time store.

**Reason and evidence:**

- Keeping a local copy current means re-downloading every series on each release, which is operational work that adds nothing to the product's purpose.
- Many series are revised periodically (for example, Chicago Fed's NFCI is revised weekly across its history; GDP and payrolls are revised in later releases). A faithful local store would need full vintage tracking, which is beyond MS2 and the course scope.
- FRED is the authoritative source; querying it directly avoids serving stale numbers.

**Consequences (accepted trade-offs):**

- The API needs `FRED_API_KEY` and outbound network access **at runtime**, not only during ingestion. Missing key, network failure, or FRED errors are operational failures (503), never `REFUTED` or `INSUFFICIENT_EVIDENCE`.
- The same claim can yield a different verdict after FRED revises a series. Responses therefore carry retrieval time and FRED's `realtime_start`/`realtime_end`, so a result is traceable even though it is not replayable.
- There is no offline `snapshot` replay mode for observations. For the demo, the backup is a **recorded run** (saved request/response, labeled as recorded), not a local data store.
- Tests use recorded FRED responses as **test fixtures** (labeled as such); they are not a data store and never serve real analysis.
- Labels for evaluation/training examples that depend on observation values (for example, synthetic support/refute mutations) must store the values they were generated from and the retrieval time, and should be regenerated before reporting if FRED has revised them.
- Respect FRED rate limits. A short-lived in-process cache is allowed, but it is not a versioned store and must not be presented as one.

**Affected requirements/interfaces/tasks:** REQ-DAT-002–006, REQ-VER-001, REQ-VER-006, REQ-UI-002–003, REQ-OPS-003–004, REQ-ML-001, AT-03, AT-11; MS2-008, MS2-010, MS2-011, MS2-015, MS2-028; D06; R07, R11; `ObservationStore` interface; `services/api/.../observations.py`; `services/rag_api`; `compose.yaml`; `Makefile`.

**Follow-ups requiring contract approval (MS2-004, Harel + Martin):** the `SnapshotManifest` contract, the `Observation.snapshot_id` and `AnalysisResponse.snapshot_id` fields, the `snapshot_id` parameter of `SeriesRetriever.retrieve`, plus the `snapshot` value of `ExecutionMode`, still exist in `packages/contracts/` and the then-current frontend types (now generated in `apps/web/api/generated/`). Proposed change: observations carry `realtime_start`/`realtime_end` and `acquired_at` instead of `snapshot_id`; `snapshot_id` and `SnapshotManifest` are removed (nothing is snapshotted); real analysis runs in `live` mode. Change Python models, JSON examples, frontend types, and tests together in one reviewed PR.

**Follow-up owner and review date:** Martin implements; Harel and Pam confirm at the next team check-in.
