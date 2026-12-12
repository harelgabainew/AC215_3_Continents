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
