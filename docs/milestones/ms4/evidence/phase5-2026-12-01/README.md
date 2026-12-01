# Phase 5 evidence, December 1, 2026

The ten scenario JSON files in this directory are **controlled fixtures**, created
by `scripts/review_phase5_offline.py`. They record original sources, old/new exact
prompts, generated schemas and computed coverage. They are not provider responses.
The accompanying [HTML preview](../../PHASE5_REPORT_PREVIEW.html) contains labelled
editorial illustrations, not model-generated claims of correctness.

The `live/` directory contains actual local API result snapshots for public
development examples: Claim before/after assessment, first failed Discussion
attempts, and corrected Discussion attempts. `live/manifest.json` records hashes
and the cumulative accounting summary. Prior failed runs were preserved. The
inferred-topic example uses a deterministic opposing fallback because no primary
opposing sources were assigned; it is not a successful model-generated opposing case.

See the [implementation report](../../documents/PHASE5_IMPLEMENTATION_REPORT.md) for exact
sessions, passing suites, corrections and unresolved semantic/classification
limitations. Ignored local logs/screenshots/raw generation receipts remain under
`artifacts/phase5-*`. These artifacts do not imply publication, deployment, an
independent accuracy evaluation or Harel's product approval.
