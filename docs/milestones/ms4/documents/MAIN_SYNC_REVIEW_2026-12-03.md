# Main and Milestone 4 synchronization review

Reviewed December 3, 2026 for Harel. Scope: fetch and compare teammates' work,
retain the seven-phase implementation, reconcile the submission branch, review
the edited deck, and validate locally and in CI. Harel explicitly chose local
tests and CI only after cloud credentials expired. No new paid provider batch,
manual cloud deployment, hosted acceptance or Canvas submission is part of this pass.

## 1. Comparison targets and integration

| Target | Commit | Meaning |
| --- | --- | --- |
| Seven-phase release | `6313b66bca879524395afeadd2a76761b3c3e2d8` | Previously merged implementation and dated hosted evidence |
| Earlier main review | `2a450f2242348a2fe9de1470f54a7d2056bbacc7` | Main after active reranker rollout |
| Fetched main | `41a9926f8b5ae1081528edef8b137312d133c57a` | Teammate UI and progress checkpoints |
| Fetched milestone4 | `66477cfa7eed010207b3f40ad508d6f49490665b` | Submission package and WebSocket lock fix |

Main already contains the seven-phase release in its ancestry. At the start,
milestone4 had two unique commits and main had 23 unique commits. The submission
packaging was not yet on main. Both branches are reconciled by merging their
history, not by replacing one tree with the other. The lockfile security changes
already agree. Only the README and startup guide needed textual conflict resolution;
their merged instructions retain the full local profile and the newer ERE examples.

Work was prepared in an isolated Windows worktree outside OneDrive. Harel's local
untracked research and audit evidence were not added to the publication. The local
PowerPoint was backed up before review. Final branch/merge hashes and GitHub check
results are discoverable from the synchronization PR and the branch histories;
the commit containing this report cannot name its own hash in its contents.

## 2. What teammates changed

| Changes on main | Effect | Retention/limits |
| --- | --- | --- |
| PRs 37 and 41 | WebSocket dependency and frontend image security fixes | Retained, without rolling locks/images back to the submission branch |
| PR 36 | Reranker training guard, six runs, MRR@5 gate, release publication, startup release loader | A release is loaded once at startup; rejected/unavailable releases retain the prior usable scorer. Offline gate tests do not prove a cloud training run happened |
| PRs 38 and 39 | New pinned RAG image and active reranking in cloud configuration | Active order is applied while protecting exact IDs/reviewed aliases. The full local MS4 profile remains shadow deliberately |
| PR 40 | Artifact Registry access for the pipeline publisher | Preserved; IAM and actual publication were not freshly exercised |
| PR 42 | Chat-like paste input, source/claim/link decomposition, evidence drawers, ERE series detail, Perspectives presentation | Replaces UI components rather than the factual engine; removed manual comment editor is replaced by the single paste box |
| `41a9926` | Claim and Discussion processing checkpoints and transitions | Reads real server stages; completed facts, report readiness, optional recovery and reading evidence remain separate |

The substantive shared-contract adapter change improves ambiguous-series error
messages and identifies conflicting series. It does not add a causal verdict or
change the ERE calculation. Comparing the original release to fetched main shows
no implementation changes under `services/api`, `ml/src` or `services/ere` (only
the ERE README changed there). Agent prompt/coverage logic and durable execution
were therefore retained, rather than rebuilt or silently removed.

## 3. Seven-phase capability check

| Original work | Integrated behavior checked |
| --- | --- |
| 1. Input and navigation | Claim and Discussion remain separate paths with example input and direct analysis |
| 2. Evidence readability | Independent factual results, original source text, claim/link decomposition and expandable numerical evidence remain available; teammate presentation retained |
| 3. Grounding and recovery | Shared argument executor, typed calculation requirements, range comparisons, factual gates and one optional recovery round remain; failed/partial results are not converted into support |
| 4. Discussion | Source ownership, multiple comments, classification, generated shared topic and per-comment checks remain; comments-only input repair described below |
| 5. Cases and assessments | Supporting/opposing cases, arbiter comparison, separate stance/tone, computed coverage, cited headlines, short Claim assessment and older-report readers remain |
| 6. ERE and reranking | Source-owned ERE predictors/target, eligibility gates, in-sample/non-causal limits, agent context, exact-ID protection and model compatibility remain; cloud reranking configuration intentionally advanced |
| 7. Latency | Durable workers and revised polling remain; the new progress UI does not replace these backend improvements |

Browser checks exercise new/edit/cancel/error/partial/recovery/report flows on
desktop and mobile. The isolated HTTP suite checks browser → Nginx → FastAPI →
ERE with recorded provider inputs. These are functional regression checks, not
proof that arbitrary new economic prose will ground correctly.

## 4. Problems found and fixed in this synchronization

1. **Comments-only input became unreachable.** The backend and input builder still
   supported `main_post: null` and `suggest_focus: true`, but new input always
   initialized the first contribution as the main post and had no way to change it.
   Restored a small **First contribution is the original post** checkbox for the
   modern service. Unchecking it retains every source as a comment and asks for an
   inferred topic during processing. It adds no review screen. Loading the bundled
   example restores its real main post and reply targets; legacy services retain
   their required-main-post path. Desktop/mobile request tests cover both choices.
2. **Fresh Windows checkouts changed frozen bytes.** Git's CRLF conversion broke
   the preparation evaluation hash test and nine ERE pipeline tests that validate
   the historical selection report. Comparing working bytes to Git objects proved
   newline conversion alone caused the mismatches. Added narrow `.gitattributes`
   rules for preparation fixtures and the hashed ERE report. Frozen labels, hashes,
   manifests and calculation behavior were not changed to make tests pass.
3. **Current documentation described shadow as universal.** Current entry points
   now distinguish active cloud configuration from deliberately shadow local MS4
   configuration, and distinguish the new UI from historical screenshots. The
   newer base-stack `.env.example` active default is preserved; only the explicit
   full MS4 profile overrides it to shadow. Merging submission packaging must not
   silently revert the team's newer base default.
4. **Submission work was absent from main.** The merge brings in the full
   `compose.ms4.yaml` profile, its configuration guard, startup instructions,
   document organization, design records and reviewed presentation.

The checkbox was also visually checked on desktop and mobile. A shared input-width
rule initially stretched it; its scoped checkbox style was corrected and a mobile
overflow assertion was added before publication. Existing visual references were
not regenerated to conceal layout differences.

## 5. Local validation

Local commands use existing locks and Docker targets. Dummy key values satisfy
Compose interpolation only; no real provider calls are made by these suites.
Logs and screenshots are in ignored `artifacts/ms4-sync-2026-12-03/` in the
integration worktree, with the deck review/backup also retained in the original
checkout's artifact directory.

| Check | Result |
| --- | --- |
| API/contracts/grounding/verification/Discussion lane | 5,521 passed after the byte-preservation fix |
| RAG lane | 178 passed; two opt-in real-checkpoint tests skipped in its default configuration |
| ML export lane | 7 passed |
| Scientific ERE lane | 57 passed |
| ERE service lane | 121 passed |
| ERE pipeline lane | 248 passed after preserving the frozen report bytes |
| Reranker pipeline gate/publication tests | 60 passed with network disabled |
| Real reranker checkpoint | Frozen CPU score/order parity passed with network disabled; optional external-example evaluation skipped without its additional input |
| Frontend contracts, formatter, lint, types, unit tests and production build | 207 unit tests passed; build gate passed |
| Browser workflows | 110 passed, four opt-in live-provider checks skipped |
| Containerized HTTP integration | 11 passed, using recorded providers and the real HTTP adapters |
| Versioned data inventory | 6,717 files passed; ignored experiments not published |
| Discussion acceptance integrity/overlap | Integrity and lexical screen passed; zero human-reviewed labels, so independent acceptance is still not ready |
| Frontend dependency audit | Six low/moderate advisories; zero unexcepted high/critical |
| Full local profile | Rendered-configuration guard passed; matched API/worker ERE flags, service selection, mounts, ports and local shadow mode retained |
| Pulumi programs / exact-head GitHub CI | See publication checks for the integrated revision; no live Pulumi preview/apply claimed |

The first `just check-all` stopped at the preparation fixture mismatch. After its
repair, API/RAG/ML/scientific ERE/service lanes passed and the ERE pipeline exposed
the second hash mismatch. That was fixed, then `just test-ere-pipeline check-web
test-infra` ran the remaining required gates. This history is retained rather than
describing the initial runs as clean.

Native Windows Pulumi tests passed for API, RAG, data and auth. The ERE symlink
rejection test hit Windows `EPERM` while creating its fixture, so ERE and the
remaining app/CI infrastructure suites are checked inside Linux instead of skipping
the security test or changing its assertion. GitHub uses Linux as well.

## 6. Submission files and edited deck

The existing organization is retained: `documents/` for plans/reports, `audit/`
for Harel's observations, `evidence/` for dated receipts, `application-design/`
for design records, and `presentation/` for the PowerPoint and notes. No historical
audit, failed-run record or ERE research plan was deleted as cleanup.

Harel approved including his edited `ms4-submission-v1.pptx`. All 16 slides were
rendered and visually inspected; the visible wording matches the previously
published deck (one text run on slide 6 was split). The included edited binary has
SHA-256 `51b2b9862eee2e09c1b744852ed6b2a3b5d388f305f62ea0aaa3472577b402cf`.
It remains a December 1 snapshot: earlier UI screenshots, shadow-mode description
and older CI figures are identified in the presentation guide, not relabeled as
new results. No new deck design or silent rewrite of Harel's edits was performed.

## 7. Release limits

- Local tests/CI do not refresh Google credentials, prove current IAM/model-bucket
  access, check deployed revisions or establish fresh hosted Claim/Discussion quality.
- Existing exact-main deploy workflows may run on publication. Their success is
  separate from new signed-in user acceptance, which is outside this pass.
- Active reranking is retained as requested. The earlier diagnostic still contains
  regressions and is not an independent promotion benchmark; current automation's
  MRR@5 gate does not erase that limitation.
- Independent human semantic acceptance, general grounding quality and held-out
  ERE forecasting remain open. ERE remains statistical context, not causality.
- Final submission administration, the chosen submission SHA and any rehearsal
  remain separate decisions; none is fabricated by this synchronization.
