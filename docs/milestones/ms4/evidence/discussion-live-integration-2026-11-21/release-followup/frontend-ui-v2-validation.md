# Narrow frontend correction and example revision

2026-11-21. Explicitly authorized after review of the first actual Load example attempt. Previous source/result files and the negative findings in [LIVE_UI_REVIEW.md](LIVE_UI_REVIEW.md) remain unchanged historical evidence.

`DiscussionResultView.tsx` now displays the verification engine's nested argument status and exact uncertainties in the source drawer. Contribution cards show the extraction-uncertainty hint when the nested argument is partial or has uncertainties, including when the outer source processing status is completed. Rendering does not change the source/job status, factual verdict, ERE gate or saved record.

The clean input-only example now uses this exact main post:

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

Its reference date is `2026-11-05`, time zone `UTC`. All four comments are unchanged from the prior example. The input helper identifies the US FRED series. This is a deliberate change to the authored development example, reusing previously exercised wording; it does not alter extraction rules or establish that the next ERE run will succeed. The old example's blocked ERE result is preserved.

| Verification | Result |
| --- | --- |
| Pinned container `npm run check` | Passed schema/format/lint/type checks, all 124 unit tests and production build; [build log](frontend-ui-v2-build.txt) |
| Focused desktop/mobile discussion browser suite | All 10 passed, including exact example request, restoration, independent source status/facts and visible nested extraction uncertainty; [browser log](frontend-ui-v2-browser-tests.txt) |
| Visual inspection | Revised mobile input and both drawer captures reviewed; new uncertainty text is readable and remains separate from factual labels |
| Dependency/transport scope | No dependency, API, driver or persistence changes; earlier full browser/HTTP/audit results remain separately dated evidence, not repeated checks |
| Patch whitespace | `git diff --check -- apps/web` passed |

Selected screenshots: [desktop disclosure](ui-shots/extraction-v2-desktop.png), [mobile disclosure](ui-shots/extraction-v2-mobile.png), [desktop example](ui-shots/input-v2-desktop.png), [mobile example](ui-shots/input-v2-mobile.png). Raw fixture artifacts remain under ignored `artifacts/discussion-release-ui/v2/`, with [hash manifest](frontend-ui-v2-artifact-manifest.json). These are offline fixture checks, not paid model acceptance. The browser driver is unchanged and the frontend is frozen for the next separately recorded release validation.
