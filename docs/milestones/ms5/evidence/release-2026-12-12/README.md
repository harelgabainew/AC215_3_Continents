# Live baseline checks - December 12, 2026

Application baseline: main `264d50c4ff7a3aba6c2d477b10849cc89e2aa029`.
These observations precede deployment of the MS5 automation and are not its
post-deploy acceptance receipt.

- [Scaling timeline](scaling.json): API HPA minimum changed from 1 to 2, two
  replicas became ready, then minimum/count were restored to 1. Every recorded
  public health response was HTTP 200. This is controlled replica scaling;
  CPU-load-triggered autoscaling and throughput were not measured.
- [Model synchronizer live baseline](model-sync-baseline.json): confirmed GCS
  publication matched the actually loaded GKE manifest; the script correctly
  returned `already_current` without a restart.
- Authenticated Claim used normal existing Google sign-in at the hosted website.
  Input: "Personal consumption expenditures fell by more than 10 percent from
  March 2020 to April 2020; therefore, industrial production fell from March 2020
  to April 2020." Both factual checks were supported: PCE 13,812.8 -> 12,249.2
  billion dollars (-11.32%); INDPRO 96.392 -> 83.6378. ERE returned 315 monthly
  observations. The generated assessment distinguished two supported facts from
  the unassessed asserted relationship. Session `7e3292c722b1cfa0e00c00ed3fc0fa75`.
- Authenticated Discussion was submitted and reached evidence/review; final
  perspectives and durable reload are still being verified.

These bounded checks do not establish general extraction/classification accuracy.
The Discussion check exposed conservative abstention on a numerical endpoint
statement and uncertain classification of an opinion/question; those limitations
remain visible rather than being counted as verified facts.
