# Submission packaging checks — December 1, 2026

The [portable receipt](verification-summary.json) records a fresh checkout and
fresh Compose project using `just ms4-up`. Only the project name and loopback
ports differ to protect the existing stack. Credentials came from documented
prerequisites; model bytes were copied unchanged. The full feature settings came
from committed overlays, not the existing customized `.env`.

Startup built the images, reingested 1,000 series into a fresh Chroma volume and
completed successfully. Six persistent services were healthy, the Claim polling
worker was running with its PID 1 command verified, and ingestion exited zero.
Claim's process check is not a heartbeat or proof of model work. The subsequent
real HTTP analyses supply that execution evidence.

One Claim and one five-source Discussion used actual Jev, RAG, FRED, ERE and Vertex:
both Claim facts were supported, ERE completed, and the Claim assessment completed.
Discussion produced four supported and one refuted numerical check, two completed
ERE model contexts across the full batch, and three completed reports. Its overall
classification remains partial. All fourteen Discussion stages completed. No
invented clarification or full-session retry was used.

Fresh browser contexts read the actual saved results through built Nginx and the
API at 1440- and 390-pixel widths. Claim evidence/assessment and Discussion
evidence/perspectives rendered without JavaScript errors or horizontal overflow.
These browser checks intercepted no responses and sent no additional POST requests.

The original populated Vertex ledger was retained: $2.095208 before, $2.168881
after, a measured $0.073673 increment within the cumulative $5 cap. Four Vertex
calls completed. The receipt records other job provider calls separately;
this accounting is not final billing, Jev pricing or cloud resource cost.
See the [bounded validation definition](../../documents/SUBMISSION_PACKAGING_VALIDATION_BATCH.md).

The full-profile configuration guard, Ruff and 15 existing CI-workflow regression
tests passed. An initial native `uv` test invocation encountered a locked Windows
virtual-environment directory; the regression suite was instead run successfully
in the existing locked API test image with current source mounted read-only and
network disabled. No files were deleted to bypass that lock.

The new MS4 PowerPoint follows the actual 13-slide MS3 source, preserving its
dimensions, typography, colors and template elements. All 16 output slides were
rendered and visually inspected; all 16 have speaker notes, and the final text-fit
check found zero overflow. Fourteen core slides have a 14:15 target, with two Q&A
appendices. The source MS3 SHA256 is unchanged. This does not attest team rehearsal.

The deck retains the earlier measured cloud-release results and labels them as
such; this local check is not substituted for the original cloud measurements.
Raw receipts/screenshots stay under ignored `artifacts/ms4-submission-2026-12-01/`.
The submission branch and exact full CI identity are recorded in the final handoff.

## Final dependency check

The first full submission CI run, [46740258533](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46740258533),
failed its frontend dependency audit at `dc651fea00137a868d4b40090d817165240f7895`.
All other substantive test jobs passed. Five high/critical advisories affected
`websocket-driver` 0.7.5, reached through Firebase Database and `faye-websocket`.
The app imports Firebase App/Auth, not Database, but the complete dependency-tree
security gate remains enforced.

A targeted lockfile update resolves `websocket-driver` 0.8.3 and its required
`websocket-extensions` 0.3.0, satisfying the existing parent ranges. The
[upstream release notes](https://github.com/faye/websocket-driver-node/blob/main/CHANGELOG.md)
document the fixes and the default removal of obsolete draft-protocol support;
the current RFC 6455 protocol remains supported. See the reviewed advisories for
[malformed handshakes](https://github.com/advisories/GHSA-c4gv-fww2-jp3r),
[message parsing](https://github.com/advisories/GHSA-v36f-rjg3-3v46),
[pong frames](https://github.com/advisories/GHSA-9g4r-f5gq-qjrr),
[fragment buffering](https://github.com/advisories/GHSA-7487-9gcw-9w8w) and
[closed-socket buffering](https://github.com/advisories/GHSA-v674-7268-hvqh).
No security exception was added. The updated audit passes with six remaining
low/moderate advisories and zero high/critical advisories. This is not a claim of
zero vulnerabilities or a new cloud deployment. Fresh-container provider checks
above precede this transitive Node dependency fix; the final exact-revision CI is
reported separately.

The patched lockfile was installed by the Docker build: all frontend checks,
including 188 unit tests, passed. The pinned browser environment passed 78 tests
with four expected opt-in skips; the isolated Nginx/API/ERE HTTP suite passed all
11 tests. The dependency audit also passed inside the rebuilt image. No browser
baselines were regenerated. Data integrity passed for all 6,717 registered files
in the isolated submission snapshot. Running that check in the ordinary working
directory also detected pre-existing unregistered audit/experiment files; those
files were preserved and not silently added to this submission or its manifest.
