# Discussion paste before Phase 3 — November 30, 2026

**Local implementation on `feat/ms4-frontend-cleanup`, base `bff5d4f`.** Harel
requested this increment before Phase 3. Phase 2 remains intact. Nothing was
committed, pushed or deployed to the cloud. Review the running app at
[localhost:5175](http://127.0.0.1:5175), **Discussion → Load example → Review comments**.

## What changed

- Discussion starts with one paste box. `Name: text` accepts multiline comments;
  blank paragraphs and one-comment-per-line are also supported. The original
  paste stays available during review. This is a deterministic local splitter,
  not a universal social-media scraper or an additional model call.
- Review every contribution, edit author/text, select the actual supplied main
  post, split at the cursor, merge adjacent text and set explicit reply links.
  Duplicate author labels keep separate source identities. Unknown/mixed authors
  are visibly unnamed. Quotes/fenced text stay within their original contribution;
  later Jev ownership/endorsement classification remains unchanged.
- Raw import bounds: 64 KiB UTF-8, 10,000 lexical tokens, 100 preview contributions.
  The existing analysis bounds remain one post plus four comments, 240 tokens per
  source and 600 total, and 8,000/16,000 characters. The UI reads the advertised
  limits and matches the backend's lexical token rule, including Unicode handling.
- Every parsed contribution starts included. An oversized draft requires explicit
  selection; excluded entries remain visible. There is no first-five truncation.
  Changing the main post, text, author, inclusion, replies or time context clears
  review confirmation. Loading/reviewing a draft creates no job.
- **Enter separately** retains the previous editor. Both drafts survive switching
  methods while mounted. Existing-job editing continues in the structured editor.
  A failed submission retains the review draft. Going back to unchanged paste
  preserves review corrections; changing paste/separation explicitly rebuilds it.

The reviewed draft submits the same `discussion-1.0` batch to the same endpoint.
No backend, shared contract, dependency, Docker or Pulumi change was necessary.
The frontend image was rebuilt and is running with the existing local stack.

## Backend findings

The old paste box was **Discussion · Demo**, using `demo/analysis.ts`; it split
lines and used illustrative analysis. The live tab used manual structured entry.
Commit `3d73467` removed the demo input tabs. That older demo is not evidence that
raw text already reached the production Discussion pipeline.

The existing live API already accepts a main post and multiple comments together:

- `packages/contracts/src/antagonist_contracts/discussion.py`: typed sources,
  unique IDs, earlier-source reply references, five-source and character limits.
- `services/api/src/antagonist_api/routes/discussions.py`: authenticated batch POST,
  request-size/schema validation, immutable/idempotent job admission.
- `jobs/repository.py`: independently checks lexical token bounds before job
  creation; preserves source-owned input and enforces admission/provider budgets.
- `discussion/engine.py`: classifies and verifies sources through the existing
  pipeline, then assembles results and optional cases. It currently processes
  stages sequentially. This increment does not change parallelism or grounding.

Raw draft offsets use browser UTF-16 indexing. After editing/splitting, origins
identify the original raw region, not exact spans of newly written text. Only
reviewed selected sources reach the job. Raw/excluded text and draft provenance
are not persisted across navigation/reload or attached to completed jobs. A real
main post is still required; independent comparison focus, no-target factual-only
mode and shared clarification remain later work.

## Verification

| Check | Observed result | Evidence |
|---|---|---|
| Full pinned Node 22 frontend gate | **157 tests passed**; contracts, format, lint, types and production export passed | [Build log](frontend-gate.log) |
| Parser tests | Nine cases cover multiline/CRLF/Unicode, repeated/unknown authors, quoted/fenced text, URLs, raw retention, selection, stale replies, split/merge and bounds | `apps/web/tests/discussion-import.test.mjs` |
| Windows Chromium, desktop/mobile | **44 passed, four opt-in live skips**; existing visual references unchanged | [Windows log](browser-windows.log) |
| Linux Chromium, desktop/mobile | **44 passed, four opt-in live skips** | [Linux log](browser-linux.log) |
| Actual Nginx → FastAPI → durable worker, controlled external providers | **10 passed**. New paste case completes five sources, retains same-name authors, gives separate source-owned `C1` evidence, restores the job, and rejects six sources with HTTP 422 | [Integration log](backend-integration.log), [integration results](integration-results/) |
| Local live provider attempt | **Intake round trip passed; analysis partial because of the existing daily token reservation limit.** One accepted batch, all five original source objects preserved, three actual Jev calls; no completed factual verification or role reports | [Manifest](live/manifest.json), [final job](live/latest-job.json), [summary](live/summary.json), [budget diagnostic](live/budget-diagnostic.json) |

Browser contract tests use intercepted responses; the integration suite uses the
real backend/worker with controlled model/data providers. Neither proves live
model accuracy. The separate live run above is explicitly not counted as a
successful factual-analysis or agent acceptance test.

### Live limitation and exact diagnosis

The first POST returned HTTP 429 `USER_JOB_LIMIT` because another discussion was
still active for the same local user. No new job was created. After that existing
job finished naturally, the explicit second attempt created
`c91ec301e0e0a7bc99e620f45415e848`. The initial rejection is preserved in
[rejected-active-job.json](live/rejected-active-job.json). `USER_JOB_LIMIT` means
one active job per user, **not** exhaustion of the daily job count.

The accepted job preserved all five authors/texts exactly, completed the main
post classification stage, and reached a partial result. Its recorded usage was
three Jev calls, 10,385 input tokens and 1,691 output tokens. The daily ledger had
191,882 of 200,000 output tokens charged, leaving 8,118. The next Jev call must
reserve 8,192, so admission to that call failed with `BUDGET_EXHAUSTED`. Verification
and subsequent comment classification could not finish; the cases were unavailable.
The job itself was well below its per-job limits. These are application budget
counters/reservations, not a measured provider bill or provider quota failure.

No counters were cleared, no limits raised, no existing job cancelled and no
further paid retry made. **A completed live-provider rerun remains outstanding
when the existing budget has capacity.** All five sources completing in the
controlled backend run establishes the batch integration; it does not erase this
live limitation.

## Screenshots

- [Desktop paste input](screenshots/desktop-paste-input.png)
- [Desktop review](screenshots/desktop-paste-reviewed.png)
- [Desktop oversized selection](screenshots/desktop-paste-selection.png)
- [Mobile paste input](screenshots/mobile-paste-input.png)
- [Mobile review](screenshots/mobile-paste-reviewed.png)
- [Mobile oversized selection](screenshots/mobile-paste-selection.png)
- [Actual live partial result](live/live-result.png)

The desktop/mobile browser screenshots use controlled responses and clearly show
that environment's synthesis-disabled indicator. The live screenshots use the
actual local provider configuration. The input, review, selection and partial
result were visually inspected; no horizontal overflow was observed.

## Reproduction and handoff

Use the component README's existing frontend/full-stack commands. Browser tests
run with `PLAYWRIGHT_BASE_URL=http://127.0.0.1:5175`; the isolated integration
project uses `tests/frontend_integration/compose.yaml` and publishes no host ports.
Temporary test containers/network were removed after saving the results. The
normal local frontend/API/worker/data stack remains running.

[Implementation hashes](implementation-files.json) identify the source reviewed
here. The [Phase 2 comparison](phase2-preservation.json) confirms 13 of its 16
recorded files are byte-identical; its frontend README was extended and two
existing tests now explicitly choose the retained structured input. Phase 2
rendering code and all four of its changed screenshot references remain intact.

`run-live.mjs --allow-live` records this one explicit provider-backed browser
check. It refuses to overwrite an accepted job's manifest. Do not treat it as a
default test; use `--output <new-directory>` and confirm available budget for a later run. No new provider
check is needed to review the paste and correction interface itself.

Phase 3 has not started. The execution plan records the moved portion of 4.1
without marking the remaining Phase 4 target/provenance/clarification work done.
