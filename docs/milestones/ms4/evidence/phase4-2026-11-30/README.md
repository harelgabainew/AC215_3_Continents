# Phase 4 offline evidence - November 30, 2026

Local candidate; no publication, cloud apply or live-provider validation. Harel
requested offline validation. Test providers are controlled; these screenshots
show the real application rendering repository/worker snapshots, not live model
answers. See [implementation and limitations](../../documents/PHASE4_IMPLEMENTATION_REPORT.md).

| Gate | Final result | Record |
|---|---|---|
| Locked API suite, network disabled | 5,421 passed; one upstream Starlette/httpx deprecation warning; 37.20 s | [API tests](api-tests-final.txt), [build](api-build-final.txt) |
| Frontend pinned Node 22 gate | Contract generation check, formatting, lint, typecheck, 171 tests, static build passed | [Frontend build](web-build-final.txt) |
| Desktop/mobile Playwright, network disabled | 50 passed; 4 opt-in real-provider tests skipped; 22.4 s | [Browser tests](browser-tests-final.txt) |
| Pulumi type/mocked-resource checks | 6 passed, including enabled flags/budgets matching API and private worker | [Pulumi](pulumi-tests.txt) |
| Actual API runtime image | Built; API and private Claim worker route import successfully | [API runtime build](api-runtime-build.txt) |
| Actual web runtime image | Built; Nginx `/healthz` returned `ok` in isolated network | [Web runtime build](web-runtime-build.txt) |
| Static checks | Ruff 0.17.6, test-lane assignment, Python schema/model equality, Compose `config --quiet`, git whitespace check passed | Observed in this work session |

Final image manifest digests (local images, not remote promotion):
- API: `sha256:c4127a022c53171933950879bf01689767dfcde8e00a81d18041638e39a30c41`
- Web: `sha256:af7282387c14e12d3855ae0a95f8b14c79f4c3ec365aa3cdb260c311e631d1a6`

[Desktop screenshot](desktop-facts.png) and [mobile screenshot](mobile-facts.png)
show two independent comments after clarification and reuse. Both were visually
inspected. No first comment is labeled as a main post; facts-only has no invented
participant avatar or Perspectives step. The next browser interaction changes the
topic and confirms the old evidence view is replaced by preparation for that revision.

The controlled workflow has 14 targeted tests in
`tests/unit/test_discussion_prepared_workflow.py`; shared source adapter tests and
private signed-task checks are included in the full API lane. Fixture generation
uses `scripts/generate_discussion_preparation_fixtures.py`, the actual repository
and stage runner, and controlled inference/observations. Production does not import
those fixtures/test providers.

Earlier intermediate files are preserved: `browser-tests.txt` records the duplicate
focus-editor failure caused by identical sibling React keys. `browser-tests-final.txt`
is the passing corrected run. `api-tests.txt` records the 5,420-test checkpoint
before the final matched Claim/Discussion worker comparison was added. All-provider
latency/quality and the hosted smoke matrix remain unmeasured. Some legacy browser
tests log refused localhost capability probes because no backend is running; their
controlled fallback paths pass. No external network is available in those test runs.

Commands are in the [rollout runbook](../../../../../infra/runbooks/preparation-rollout.md).
The main `--target browser-tests` build runs the full frontend gate; `--retries=0`
ensures the final browser count does not conceal passing retries.
