# FRED verification and verdict-model integration — October 16, 2026

> **Historical integration record.** The selector/verdict model design and fresh-checkout/model-path instructions below describe October 16. [D22](../../decisions/D22-active-reranking-and-model-retirement.md) later retired those models; [compositional integration](../../../golden_dataset/integration-report-2026-10-18.md) added contract 0.8.0. Use the [current setup guide](../../../README.md#setup-and-installation) for normal operation. The original measurements and design account remain historical.

**October 16 integration update:** [D19](../../decisions/D19-chunked-metadata-integration.md) combines sentence-chunked metadata retrieval with the pinned catalog and complete-chunk readiness checks. The analysis API continues to own validated FRED observation requests; the deterministic verifier remains authoritative. Earlier planning text below is historical where superseded.

This update takes the project from a metadata/RAG service and frontend scaffold
to a working quantitative-claim pipeline. It builds on Martin's merged FRED
metadata acquisition, cleaning, embeddings and Chroma search. Harel's requested
integration adds executable claim interpretation, live observations, exact
verification, model training/evaluation, frontend evidence and Docker tests.

## What changed

1. **Catalog and retrieval:** pin 1,000 popular FRED series, generate 3,000
   executable explicit-ID examples, and index metadata idempotently. Exact IDs
   and reviewed aliases have priority over semantic neighbors. Chroma stores
   metadata and embeddings, not the time-series histories.
   Git preserves the catalog's exact bytes so its content fingerprint stays
   compatible with Chroma collections and model artifacts across operating systems.
2. **Live numerical verification:** fetch only the required dates or annual
   windows from FRED. Check units, population, frequency, adjustment, missing
   values and retrieval provenance before calculating. Support higher/lower/
   unchanged comparisons, unit-aware amounts, relative percentage changes,
   monthly year-over-year comparisons and complete 12-month annual means for
   UNRATE, PAYEMS and CPIAUCSL. Exact rational arithmetic controls the verdict;
   display rounding cannot change a direction test.
3. **Modeling:** retain the optional three-series logistic-regression selector,
   but make the primary learned target a four-class verdict: SUPPORTED, REFUTED,
   NO_CONCLUSION or OUT_OF_SCOPE. Train a portable decision tree from structured
   claim/evidence features. It never receives the correct verdict or the
   verifier's explanation as a feature.
4. **Authoritative verifier:** following Harel's explicit choice, the learned
   verdict runs in shadow mode. Contract v0.5.0 reports its prediction separately
   in `claim_results[].verdict_model`. The deterministic result controls the UI;
   even a wrong model prediction cannot override it. Dependency failures return
   HTTP errors, not truth judgments.
5. **Frontend and packaging:** preserve the existing React app, add a searchable
   catalog example picker, render actual observations/calculations and show
   model provenance. Add reproducible API/RAG/ML containers, frontend production
   builds, test profiles, training jobs and GitHub Actions checks.

## Data, artifacts and evaluation

- The metadata catalog and generated templates are committed. Templates have no
  assumed truth label; their numeric verdict is calculated when requested.
- The selector dataset has 288 synthetic claims with saved FRED observations.
  The verdict dataset has 1,206 synthetic cases: 810 train, 192 validation and
  204 test. Original source pairs and their mutations stay in one partition.
- The verdict cases include missing/invalid evidence, unclear interpretation,
  unsupported methods, equality, tiny changes, and amounts that are too high or
  too low. Invented observations are explicitly marked synthetic.
- The verdict model achieved 204/204 on its synthetic test partition. This is a
  development benchmark with shared templates and engineered policy features,
  not proof of accuracy on naturally written claims. Independent human-reviewed
  evaluation remains necessary.
- `.env`, API keys, model weights, local caches and Chroma data are excluded from
  Git. Training commands regenerate the local artifacts. Small evaluation
  reports and recorded HTTP evidence are committed separately.

## Validation

The release checks run the API/contract/integration suite, RAG suite, real ML
training/export tests, frontend tests and production build. Live checks exercise
the original comparisons, expanded calculations and all four model classes.
Exact counts and the current publishing result are recorded in the
[project tracker](../../PROJECT_TRACKER.md); detailed historical evidence is in
the [evidence index](evidence/README.md).

## Run from a fresh checkout

Use the [root quickstart](../../../README.md#setup-and-installation) with Docker Desktop and a FRED
API key in root `.env`. Leave both model paths empty for the base verifier.
The frontend runs at `http://127.0.0.1:5175`.

To add the primary verdict model, follow
[Historical classifier reproduction](../../research/retired-models.md).
The optional series selector has a separate training command. Both models load
existing artifacts at startup; neither trains during an HTTP request.

## Remaining work

Independent human-reviewed raw-claim evaluation, broader language and operation
coverage, team review, a clean setup rehearsal on another machine, and the
milestone presentation/submission remain open. This update does not claim those
tasks are complete. The bounded implemented scope is defined by decisions
[D15](../../decisions/D15-unrate-first-slice.md),
[D16](../../decisions/D16-fred-1000-examples.md),
[D17](../../decisions/D17-calculations-and-selector.md), and
[D18](../../decisions/D18-verdict-model-target.md).
