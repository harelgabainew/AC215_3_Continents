# First real-provider browser run — SYNTH-001

This is a development diagnostic, not independent semantic acceptance. Only the selected case's input was passed through the live UI. The run made one submission, with no retry or second case.

- Original run: `browser-live-01/manifest.json`, `submitted-1.json`, `response-*.json`, `latest-job.json`, `input.png`, `stopped.png`.
- Job: `8d625921124d939450c2e787c63eef22`, terminal `partial`, revision 139.
- UI source mapping: `post → post`; `c1` through `c4 → comment_1` through `comment_4`. Original wording, supplied authors, replies, reference date and time zone were preserved.
- After the frontend repair, a read-only inspection restored the same persisted job: `browser-live-01-inspection/result.json`, `result-desktop.png`, `result-mobile.png`. Its manifest records zero submissions.

## Findings from the actual receipt

The main post says U.S. unemployment increased from May to June 2020. Its bound C1 received `REFUTED`, using acquired FRED UNRATE observations of 13.2 in May and 11.0 in June, a difference of -2.2 percentage points. The receipt includes acquisition time, current-vintage policy, exact periods, series identity and the source URL. The UI preserves the post's expressed supporting stance separately from this factual verdict.

The undated comments “Unemployment went up” and “Unemployment fell from 13.2% to 11%” have `needs_clarification` execution outcomes and no factual result. Their reply links did not silently supply dates. The anecdotal statement remains present, with a skipped numerical check. The reaction remains present with no invented factual analysis. Partial classification uncertainty for the post and anecdote remains visible. This review did not compare model output against answer labels.

Both generated cases were rejected with `generation_provider_error`; the arbiter was unavailable with `case_unavailable`. There is therefore no generated prose to score for semantic correctness. The repaired UI shows the partial result and explicit role failures while retaining factual evidence. Stage execution completion is distinct from acceptance of a generated report.

## Frontend defect discovered and repaired

The first browser run received later server revisions, but the UI froze on an early progressive result. `acceptDiscussionRevision` treated every non-null evidence revision as final. Production emits partial results before assembly, whose evidence hashes legitimately change as source work finishes. The guard now permits those changes until the `assemble` stage completes, then freezes evidence for role generation. A dedicated unit regression and the browser partial-results scenario cover that boundary. The original stopped screenshot is preserved; it is not presented as successful UI validation.

After rebuilding only the local evaluation web service, the same job restored correctly through GET requests. Desktop and mobile screenshots were reviewed. All five contributions and all three explicit role outcomes are visible; the contribution table scrolls within the narrow page instead of widening it. The provider failure is a separate backend/generation diagnostic and is not resolved by the frontend repair.
