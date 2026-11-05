# experiments — personal investigations

Personal research and training history. The [MS3 draft](../docs/milestones/ms3/PLAN_ms3_v2.md)
identifies proposed next investigations; an experiment folder is not evidence
that its capability is deployed.

Martin's predictor-selection prototype now has a tested package, frozen-report
service and optional application attachment. The original notebook/helper remain
here unchanged; [the review handoff](../docs/milestones/ms3/ERE_MARTIN_REVIEW.md)
maps them to the maintained implementation and records its limits.

Personal sandboxes for **Harel**, **Pam**, and **Martin**. Runtime code must never import from here. Promote reusable code into `ml/` or a service, with tests.

Use one dated folder per experiment, e.g. `harel/2026-10-08-series-baseline/`, containing a note with: question, data, environment/command, result, limitations, next action. Large inputs and weights stay outside git.
