# Working in The Antagonist

## Read the right sources

- Start with [README.md](README.md) for implemented behavior and local setup, then
  [docs/README.md](docs/README.md) for the documentation map.
- Use the [current architecture](docs/architecture/current-technical-architecture.md),
  [verification flow](docs/architecture/claim-verification-flow.md) and the relevant
  component README before changing an interface or runtime behavior.
- [PLAN_ms3_v2.md](docs/milestones/ms3/PLAN_ms3_v2.md) describes planned MS3 work.
  [PROJECT_TRACKER.md](docs/PROJECT_TRACKER.md) records task status and evidence.
  Proposed modules, endpoints and cloud jobs are not implemented capabilities.
- Check executable code, contracts, locks and configuration when a document conflicts
  with the implementation. Correct current documentation; preserve dated evidence.

## Implementation boundaries

- The live application extracts one person's argument with Jev, verifies eligible
  subclaims independently and records factual gates. Contract 0.10.0 can attach
  optional ERE statistical context (`ere_live`) after a passed gate. The service
  under `services/ere` fits the conclusion's FRED series against one to three
  premise series ("A and B therefore C") plus five monthly controls on demand from
  fresh FRED data, using `ml/src/antagonist_ml/ere/`.
  The frozen-report service (v1), its offline runner and the Vertex AI bundle
  pipeline were removed on November 30, 2026; their MS3 records are history.
  ERE is in-sample predictor-selection context, not causal assessment or a new
  factual verdict. Service failure never changes completed factual results.
  See [the current argument flow](docs/architecture/argument-verification-flow.md).
  Discussion/screenshot demos,
  placeholder files and a passing fixture test do not establish live functionality.
- RAG ranks metadata candidates; typed grounding and deterministic verification
  control historical results. Ranking scores are not truth probabilities.
- Production code must not import from `experiments/` or golden answer specifications.
- Shared schemas originate in `packages/contracts/src/antagonist_contracts/models.py`.
  Follow the [contract guide](packages/contracts/README.md) to update producers,
  exported schemas, generated frontend types and runtime guards together.
- Use component uv/npm locks and existing Compose/just commands. There is no root
  Python installation. See [environment setup](docs/engineering/environment-setup.md),
  including the Windows/WSL Git note when working in that checkout.

## Verification and documentation

- Follow [CONTRIBUTING.md](CONTRIBUTING.md) and the [test guide](tests/README.md).
  Run checks appropriate to the changed behavior; distinguish offline fixtures,
  real-model checks, live provider checks and cloud execution.
- Keep current guides aligned with code. Use the status/authority conventions in
  [docs/README.md](docs/README.md#documentation-maintenance); do not invent completion,
  evaluation results, submitted hashes or teammate approval.
- Preserve historical measurements, authorship and superseded decisions. Keep the
  November 3 audit plan pinned; newer planning does not replace its review baseline.
- Harel is the sole reviewer for the MS3 plan audit, which is Finished. Preserve
  his observations and the pinned review target; reopen the audit only at his
  request. Martin's and Pam's scaffolds are retired and require no audit work.
  Check supporting repository and assignment evidence when continuing planning.
  The optional decision record can capture actual follow-up decisions without
  waiting for additional audits or a meeting. Record who made each decision;
  do not infer team agreement or resolve engineering questions from audit completion.
- Current work allocation is in [docs/team/README.md](docs/team/README.md). Historical
  owner comments and MS2 TODO markers are not the current task board.
