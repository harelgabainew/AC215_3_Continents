# Phase 6 branch publication ? December 1, 2026

Harel authorized rechecking and publishing this candidate to
`feat/ms4-frontend-cleanup`, then starting Phase 7. This includes the previously
uncommitted Phase 3?5 candidate on which Phase 6 depends. It does not merge main
or deploy any cloud service.

The exact publication selection combines PHASE5_PUBLICATION_FILES.txt and
PHASE6_PUBLICATION_FILES.txt, excluding local experiments and historical audit
extras. All existing tracked edits are included. An isolated checkout of the
branch plus this selection passed Ruff, test-lane assignment, whitespace checks
and data integrity (6,686 versioned data/evidence/pointer files). No credential
patterns were found in selected files. The data manifest was generated in that
checkout, so it does not reference deliberately unpublished local experiments.
Local saved sessions, private environment configuration and unrelated files are
preserved.

The current implementation and its full validation evidence are recorded in
[PHASE6_IMPLEMENTATION_REPORT.md](PHASE6_IMPLEMENTATION_REPORT.md): 5,484 API
tests, ERE and RAG lanes, frontend unit/build and browser checks, actual checkpoint
comparison, real FRED/model checks, container builds and Pulumi tests. These are
local results; GitHub CI must separately pass on the published SHA. Cloud still
runs older images; neither v3 model logging nor the new reranker path has been
demonstrated in the deployed revision. Reranker remains shadow-only locally.

Phase 7 starts by measuring the existing durable workflow; there is no new UI,
provider, concurrency or deployment change in this publication.
