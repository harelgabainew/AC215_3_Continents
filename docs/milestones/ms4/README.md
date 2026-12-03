# Milestone 4

**December 3 update:** [Main/MS4 synchronization, changes and tests](documents/MAIN_SYNC_REVIEW_2026-12-03.md).
This is the current integration entry point. It distinguishes retained backend
capabilities, the teammate UI/reranker changes and local/CI verification from the
December 1 hosted release. The presentation has now been refreshed with the
current interface, active cloud reranker status and December 3 test results.
Older example measurements retain their dates; see the presentation guide for
provenance.

**Submission presentation:** [MS4 deck and rehearsal notes](presentation/README.md),
using the supplied MS3 PowerPoint design. See the [current application design](application-design/README.md)
and [submission readiness review](documents/SUBMISSION_READINESS_REVIEW_2026-12-01.md).


Harel authorized the audit fixes, merge and Pulumi release on December 1, 2026.
The release is merged and deployed. The release record separates local tests,
exact-commit CI and the bounded hosted checks from remaining quality limitations.

- [Change summary: main versus our candidate](documents/CHANGE_SUMMARY.md)
- [Release fixes, validation and deployment](documents/RELEASE_RECORD.md)
- [Submission deck in the MS3 design](presentation/ms4-submission-v1.pptx)
- [Fresh-container submission packaging checks](evidence/submission-package-2026-12-01/README.md)
- [Merge and deployment readiness audit](documents/MERGE_READINESS_AUDIT.md)
- [Document register and retained history](documents/DOCUMENT_REGISTER.md)
- [Execution plan](documents/MS4_EXECUTION_PLAN.md)
- [Harel's completed audit](audit/audit-harel.md)
- [Validation evidence](evidence/merge-audit-2026-12-01/README.md)
- [Corrected release and hosted validation](evidence/release-2026-12-01/README.md)

All 45 previously loose Markdown documents are now in `documents/`, with their
original names. The former root README is retained there as the chronological
[implementation record](documents/README.md). Earlier dated statements in that
record describe their original checkpoints, not current release status.

`audit/`, `evidence/`, `previews/` and `ci-and-testing/` retain their existing
structure and assets. HTML prototypes and dated publication lists remain in this
directory. No research plans, failed-run receipts or historical evidence were
discarded. Use the document register to distinguish current guides from history.
