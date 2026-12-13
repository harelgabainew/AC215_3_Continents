# Historical research archive

The v1 working tree retains serving code, active training, tests and submission
evidence. Inactive experiments and retired MS2 scripts are recoverable from the
lightweight [`archive/pre-v1-cleanup` tag](https://github.com/harelgabainew/AC215_3_Continents/tree/archive/pre-v1-cleanup),
which points to `0dc571633e6d042c8a032e385db939a6a3936d94`.
This index avoids another copy of the same notebooks and provider dumps.

| Historical material | Preserved source |
| --- | --- |
| Argument decomposition, Jev grounding v1-v4, FRED handoff and golden-grounding studies | [Harel's research](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel) |
| MS4 classification v1-v3, discussion synthesis/verification and Jev evaluation | [Research index and dated reports](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/README.md) |
| Predictor-selection notebook and original helper | [Martin's prototype](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/martin) |
| Personal notebook/note/prototype placeholders | [Original experiment tree](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/experiments) |
| Retired parser smokes and empty MS2 evidence exporter | [Archived scripts](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/scripts) |
| Comment-only configuration and API/agent placeholders | [Original configuration](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/configs) and [service tree](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/services) |
| Earlier root README and dated announcements | [Pre-consolidation README](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/README.md) |
| Early MS4 Discussion design | [Static focus mockup](milestones/ms4/PHASE4_FOCUS_PREVIEW.html) |

The two [active training workspaces](../experiments/README.md) remain in the
current tree. The browser evaluator's frozen development input now lives under
[tests/fixtures/discussion-evaluation](../tests/fixtures/discussion-evaluation/README.md).
Its contents are unchanged and it is not an independent acceptance set.

[Milestone deliverables](../docs/milestones/README.md), submitted evidence,
and the finished MS3 audit remain available in this branch. Historical results
must be read with their original date, code version, failed attempts and limits.
This cleanup does not upgrade their accuracy or validation status.

To reproduce an old study, use a separate checkout of the archive tag and its
documented environment. Do not copy legacy modules into the serving packages.
No Git history has been rewritten; a full-history clone still includes the old
blobs. The tag does not include ignored files or separate uncommitted work.

## Local evidence

Some dated reports refer to local working files. Their filenames preserve provenance. The public records below document findings and limitations without publishing browser state, job databases or raw provider captures.

| Historical material | Available record |
| --- | --- |
| November 29 grounding, Discussion and ledger experiments | [Grounding diagnosis and recovery examples](../docs/milestones/ms4/documents/PHASE3_GROUNDING_DIAGNOSIS_REPORT.md) and [implementation plan](../docs/milestones/ms4/documents/GROUNDING_RECOVERY_IMPLEMENTATION_PLAN.md) |
| November 30 code review, local probes, screenshots and logs | [Review findings](../docs/milestones/ms4/audit/CODE_REVIEW_FINDINGS_2026-11-30.md) and [recorded baseline](../docs/milestones/ms4/evidence/phase0-2026-11-30/README.md) |
| ERE modeling review and local replay | [Review methods and results](../docs/milestones/ms4/documents/ERE_DYNAMIC_MODELING_REVIEW.md) and [original frozen pilot](../docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) |
| Local interface regression captures | [Observed behavior](../docs/milestones/ms4/documents/PHASE34_UI_FLOW_REGRESSION_DIAGNOSIS.md) and [restoration checks](../docs/milestones/ms4/documents/PHASE34_UI_FLOW_RESTORATION.md) |
| Local Discussion job backup | [Release follow-up and limitations](../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/README.md) |

For the frozen MS3 audit, open [the November 3 checkout](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/docs/milestones/ms3/PLAN_ms3.md). Its original relative source links resolve in that revision.
