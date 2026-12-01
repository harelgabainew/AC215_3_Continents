# Milestone 4 submission handoff

Prepared December 1, 2026 after Harel authorized the readiness fixes.

## Submission material

- [Presentation and speaker notes](../presentation/README.md): MS3 design, fourteen
  timed slides plus two appendices; the original MS3 PowerPoint is unchanged.
- [Current application design](../application-design/README.md): current UI,
  solution/technical architecture, data flow, runtime sequence, API contracts
  and code organization. The earlier design record and genuine MS2 screens remain.
- [Root quickstart](../../../../README.md#setup-and-installation): full
  `just ms4-up` startup with one-time credential/model prerequisites.
- [Fresh-container validation](../evidence/submission-package-2026-12-01/README.md):
  real Claim/Discussion, ERE, reports, desktop/mobile rendering and retained costs.
- [Test commands](../../../../tests/README.md) and
  [previous deployed release](RELEASE_RECORD.md): offline tests and hosted evidence
  are separate from model-quality acceptance.

The packaging preserves UI/product logic, service names, schema, Dockerfiles and
Pulumi resources. It adds a coherent local Compose profile and configuration
guard, reconciles instructions and prepares submission artifacts. Final CI also
identified five high/critical advisories in Firebase's transitive Node WebSocket
dependency. The frontend lock now resolves `websocket-driver` 0.8.3 and its
required `websocket-extensions` dependency 0.3.0, within existing parent ranges;
no audit exception or application dependency declaration was changed.
See the [verification record](../evidence/submission-package-2026-12-01/README.md).
The hosted release remains the version pinned in the release record; publishing
this submission branch does not deploy it.

## Branch and exact revision

The required submission branch is `milestone4`. Obtain its full hash after the
final push and successful full Tests run:

```powershell
git fetch origin milestone4
git rev-parse origin/milestone4
gh run list --branch milestone4 --workflow Tests --limit 5
```

Match the successful run's `headSha` to the full 40-character commit. A scoped PR
pass or an older main pass is not the final submission check. The dated release
measurements remain pinned to their original revisions. Final publication/CI
receipts are supplied in the completion handoff, rather than inventing a future
commit hash inside the commit itself.

## Canvas and human review

Submit that full hash for Milestone 4 in the [course Canvas](https://canvas.harvard.edu/courses/170012).
Use the assignment reached from the enrolled course; verify its identity before
submission. The [official brief](https://harvard-iacs.github.io/2026-AC215/milestone4/)
sets December 1, 2026 at 10:00 PM Eastern, which is December 2 at 05:00 in Israel.
No Canvas receipt has been obtained by this work; available tools did not provide
an authenticated Canvas session. This file is preparation, not proof of submission.

Harel confirmed the assigned TF has successfully signed into the website. GitHub
teaching-account repository access was independently checked. No further access
change or staff impersonation was needed.

The original submitted MS1 mockup is still unconfirmed; the design document labels
the actual MS2 implementation captures accurately. The team must review/rehearse
the deck and be able to explain the code. Speaker notes and a timing target do not
establish that rehearsal or teammate approval.

## Limits to state during the demonstration

Discussion classification may remain partial while numerical checks and reports
complete. Grounding is not universally reliable. ERE provides in-sample statistical
context, not causal proof or established forecast improvement. Reranking remains
shadow because diagnostics contain regressions. Provider latency and unfixed
upstream security findings remain documented. These are explicit limits, not
results concealed by a passing CI run.
