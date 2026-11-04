# Argument integration verification — November 4, 2026

The integration plan was pushed to `main` as `c0897de`. This evidence describes
subsequent local implementation and validation; it is not a GitHub CI or cloud
deployment result. Production uses Jev extraction, per-statement RAG grounding,
FRED observations, deterministic calculations and factual relationship gates.
The Single claim workspace shows the original argument, independent subclaims,
selected evidence and separately unassessed relationships. ERE is not implemented.

## Actual provider checks

[Six-case summary](summary.json): all nine extracted historical claims reached
FRED and the verifier. An independent arithmetic audit agrees with all nine
results, including an amount change, annual averages and a cross-series comparison.

| Submission | Claims | Verdicts | Receipt |
| --- | ---: | --- | --- |
| UNRATE May–June 2024 | 1 | Supported | [single](single.json) |
| Inflation then unemployment | 2 | Refuted; supported | [linked](linked.json) |
| UNRATE, PAYEMS and CPIAUCSL | 3 | Supported; supported; refuted | [three](three.json) |
| UNRATE change of 0.2 percentage points | 1 | Supported | [amount](amount.json) |
| UNRATE annual average, 2022–2023 | 1 | Refuted | [annual](annual.json) |
| UNRATE below FEDFUNDS, June 2018 | 1 | Refuted | [cross](cross.json) |

The fully live browser check also passed through Nginx → production API → Jev →
RAG → FRED. It submitted the linked argument, selected C2 and opened its evidence:
[browser receipt](browser-response.json), [desktop screenshot](browser-desktop.png).
C1 is refuted, C2 is supported, and the factual gate fails without changing C2's
verdict. The relationship remains `not_assessed`. The [mobile screenshot](replay-mobile.png)
uses recorded providers with three independently selectable subclaims.

These are selected smoke cases, not an independent extraction-accuracy benchmark.
Graph status can remain `partial` even with model-assessed complete coverage:
source spans are retained, but semantic completeness is not certified. The UI
keeps that limitation visible. Unsupported forms and known abstentions remain
explicit; there is no invented result for them.

## Verification performed

- Backend, contract, historical golden and ML regression suite: 3,542 passed
  including the final evaluation-script and binary-inventory checks. Linux API test image:
  3,533 passed (the separate six ML tests are outside that image's command).
- RAG test image: 87 passed, two skipped.
- Frontend unit/runtime-contract checks: 73 passed; formatting, lint, type checks,
  generated-contract checks and Linux production build passed.
- Browser integration through the proxy and API with recorded providers: four passed.
- Desktop/mobile workflow and visual checks: 16 passed, two opt-in live tests
  skipped by default, on each of Linux and Windows. Four input-screen snapshots
  changed for the reviewed copy; unrelated screen baselines were retained.
- Explicit real-provider desktop browser run: one passed in 19.4 seconds.
- Final golden-evaluator/data-inventory compatibility checks: 27 passed.
- Dependency audit: no unexcepted high/critical findings; five lower-severity
  advisories remain under the existing policy.

The Windows native web build emitted its build output and then hit a libuv
shutdown assertion; that command did not pass. The pinned Linux Docker build
passed. Deprecation warnings remain in the Python test tooling.

New regression coverage lives in root `tests/` for Jev transport and bounds,
exact recorded prompts, source spans, shared context, one/three/six statements,
overflow, negation, conditional/OR structures, abstentions, independent arithmetic,
partial dependency failures, cancellation, contract ownership and factual gates.
Browser tests live alongside the existing frontend tests. Historical regex tests
run against `tests/reference/`; they are not Jev accuracy measurements. Production
imports neither that reference code nor experimental runners or golden labels.

The live golden evaluator now accepts validated argument receipts. A sentence
label cannot score a multi-statement relationship: those cases remain abstentions
in the denominator; provider failures remain errors. It never selects the first
subclaim and silently treats its verdict as the verdict for the entire argument.

## Reproduction and remaining work

See [test commands](../../../../../tests/README.md),
[fixture provenance](../../../../../tests/fixtures/jev/README.md),
[implemented architecture](../../../../../docs/architecture/argument-verification-flow.md)
and [Pam's deployment requirements](../../../../../infra/runbooks/credentials.md).
`protocol.json` fingerprints the implementation and fixtures after validation;
receipts retain their actual run metadata. The first six receipts precede the
wording-only fix that makes failed comparisons explicitly say “does not hold.”
The browser receipt includes that fix; the calculations are unchanged.

A fresh independent extraction acceptance set, ERE design/training, relationship
assessment and cloud rollout remain outstanding. The old production grounder was
removed; rollback requires a coordinated release revert. API and frontend must
ship together with backend Jev/FRED secrets. Task-owned test containers are
removed after validation; existing user containers, volumes and data are retained.
