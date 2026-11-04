# Argument integration follow-up — November 4, 2026

The implementation and experiments are prepared for publication to `main` after
this review. This record describes actual local verification; GitHub Actions and
cloud deployment are separate. The normal Compose application is running at
<http://localhost:5175> for Harel's UI review, with its existing catalog and trained
reranker. Existing data volumes are retained.

## Review changes

- Reconciled maintained Markdown across the repository with the implemented
  Jev flow; see the [documentation review](../../../../engineering/argument-documentation-review-2026-11-04.md).
  Pinned plans, Harel's finished audit and dated measurements remain historical.
- Made the default Single claim example a two-claim inflation → unemployment
  argument. It stays within one person's submission.
- Fixed cancelled edits retaining discarded text, preserved original wording and
  source context after edits, and made extraction errors explicit.
- Made cancellation/deadlines stop subsequent FRED and supplemental RAG calls;
  the FRED current-only retry now consumes the same request budget.
- Prevented contradictory OR-group membership from being verified as an asserted
  fact. Both contract implementations reject passing gates involving alternatives
  or unresolved date/subject context.
- Retired the reranker scripts' obsolete regex/one-result assumptions. Current
  tools check metadata ranking; Jev/FRED analysis has its own smoke tests. Originals
  are archived, and shadow reports cannot overwrite prior evidence.
- Registered compressed fixture and experimental evidence archives by exact bytes
  in the data inventory. Existing datasets and labels were not rewritten.

## Verification results

| Check | Result |
| --- | --- |
| API Docker suite: unit, contracts, historical golden and new argument integration | 3,548 passed |
| RAG Docker suite | 87 passed, two opt-in checks skipped |
| ML export Docker suite | Six passed |
| Isolated reranker training environment, network disabled | Seven passed |
| Source data/evidence inventory | 163 files verified; integrity validator tests passed |
| Frontend contracts/format/lint/types/unit checks and Linux production build | Passed; 76 Node tests |
| Production proxy/API browser integration with recorded external providers | Five passed |
| Linux desktop/mobile workflow and visual checks | 16 passed, two live opt-in checks skipped |
| Windows desktop/mobile workflows using the Docker-built static bundle | 16 passed, two live opt-in checks skipped |
| Explicit live browser test submitting the default example | One passed, 15.1 seconds overall |
| HTTP smoke through the running proxy/API | One/two/three-claim submissions passed |
| Extended actual-provider smoke | Six submissions, nine eligible claims verified |
| Independent arithmetic on those nine live results | Nine agreed |
| Dependency audit | No unexcepted high/critical; five lower-severity advisories remain |
| Trivy scan of the shipped Nginx runtime | Zero high/critical findings |

Only the four input-screen snapshots changed for the new example, reviewed at
desktop/mobile widths on Linux and Windows. The existing Python tooling emits a
Starlette deprecation warning. Native Windows bundling was not used as acceptance:
the earlier libuv shutdown limitation remains documented in the
[first integration report](../argument-integration-live-2026-11-04/README.md).

The historical regex/golden counts above are regression protection, not Jev
accuracy scores. New tests cover production Jev recordings, contract ownership,
relationships, per-claim failures, cancellation and request limits. There is no
production import from the old grounder or experimental runners.

## Receipts and workflow

- [Live browser response](live-response.json) and [result screenshot](live-argument.png).
- [HTTP proxy smoke](http-smoke.json).
- [Extended live summary](extended-live/summary.json), with each response alongside it.
- [Independent arithmetic audit](arithmetic-audit.json).
- [Runtime security scan summary](container-security.json).
- [Current workflow and diagram](../../../../architecture/argument-verification-flow.md).
- [Reproduction commands](../../../../../tests/README.md).

The default example yields C1 **refuted**, C2 **supported**, and a failed factual
relationship gate. C2 remains supported independently. ERE is not built, so the
relationship itself remains **not assessed**. Unsupported/uncertain statements
stay visible without fabricated results. Fresh independent model acceptance,
ERE research/training and cloud deployment remain open MS3 work.
