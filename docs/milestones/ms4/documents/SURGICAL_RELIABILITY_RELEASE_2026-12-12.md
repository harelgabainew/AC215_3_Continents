# Surgical reliability release, December 12, 2026

This record describes the implementation and local evidence for publication from
main baseline `0d33829cafc38d6cddf40f4a9e87e5f8714a8f1f`. CI, Pulumi apply and hosted
acceptance are separate observations; this implementation record does not claim a
completed cloud rollout.

## Application changes

- Derived year-over-year percentages no longer inherit the native series' count
  or currency scale; incompatible derived-rate scaling abstains.
- Explicit incomplete or uncertain extraction coverage stays partial through Claim
  and Discussion completion/recovery, preserving successful factual results.
- Final writer packets retain source-specific coverage, uncertainty and existing
  vintage warnings. Current observations do not reconstruct historical releases.
- Structured statement logs identify the last pipeline stage, outcome, candidate
  count and versions without including source text or credentials.
- Argument retrieval requests twenty metadata candidates. The trained reranker
  continues scoring its existing first-five window.
- Grounding feedback identifies known missing fields and unsupported operations.
- First-pass highest/lowest grounding uses the existing whole-interval verifier:
  one measure, explicit dates and boundary semantics, 2–120 monthly/quarterly
  observations, ordinary or explicit strict ties, and optional monthly year-over-year
  readings. It cannot silently substitute an endpoint comparison.

Public schemas, confidence thresholds, retry limits, factual gate rules and ERE
implementation are unchanged. No production import uses experimental code or
expected answers. The original undated headline remains unresolved rather than
acquiring an invented date or truth label.

## Local evidence

The initial five fixes and range/feedback follow-up passed 5,621 API checks in
locked Docker tests with network disabled, including 93 new controls across
`test_surgical_reliability.py` and `test_surgical_followup.py`. The preceding RAG
lane passed 178 tests with two optional skips, the real reranker checkpoint parity
check passed separately, and the browser integration suite passed all eleven cases
before and after the initial five fixes.

Live Jev, local real retrieval and FRED comparisons exposed a concrete error: a
June 2020 unemployment "highest since March" assertion was previously supported
from just the two endpoints, ignoring April's higher value. The whole-interval
check correctly refuted it. An August 2024 high checked all four relevant months
and allowed the ordinary tie. Missing-year, unclear-boundary, unsupported daily
range and combined-quantity controls remained unresolved. Eight additional live
grounding probes supplied catalog candidates directly; these do not establish
retrieval or extraction accuracy. One ordinary low-range input remained below the
unchanged confidence threshold.

A small prompt-deduplication study ran first: forty live calls across ten saved
component requests, with two repetitions per arm. It saved 9.65% of input tokens
but changed four paired choices and produced sixteen choice/threshold differences.
It failed its frozen acceptance gate and was not adopted. These differences are
not counts of incorrect final verdicts or an independent accuracy benchmark.

Detailed research captures remain local under
`experiments/harel/surgical-implementation-2026-12-12/` and
`experiments/harel/surgical-followup-2026-12-12/`; the release does not publish their
provider captures or baseline source copies.

## Release checks

Main's previous CI run failed because six assertions still expected seven Pulumi
stacks after the GKE work added two. The updated tests expect nine and cover both
new stack filters; the CI gate itself is unchanged.

The hosted website and the Hosting stack both currently select the GKE URL.
Post-deploy smoke previously compared that configured URL against Cloud Run and
failed despite the intended cutover. `WEB_API_URL` now comes from the Hosting
stack's actual `apiUrl` output. The smoke script checks the website configuration
against that value while retaining separate health/auth/CORS probes against the
deployed Cloud Run API. Three offline controls preserve this separation and the
failure on a genuinely wrong website configuration. A live pre-release comparison
reproduced the old mismatch, then passed all six probes with the corrected check.

The deployment order is full Tests on the exact main SHA, the API Pulumi stack,
then the GKE apps Pulumi stack with smoke enabled and ingest disabled. GKE copies
the live API/worker image only when its stack runs. The existing website cutover,
index, model artifacts and component switches are retained.
