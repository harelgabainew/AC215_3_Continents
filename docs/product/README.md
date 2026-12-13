# Product guide

Use [the walkthrough](../PROJECT_GUIDE.md) to try an example. [UI decisions](ui-decisions.md) explains what the user can infer from each view. The [requirements](../SRS.md) connect that behavior to implementation and checks.

| Task | Design | Implementation |
| --- | --- | --- |
| Check a person's argument | [Claim flow](../architecture/claim-verification-flow.md) | [Web workspace](../../apps/web/README.md) |
| Compare speakers | [Discussion flow](../architecture/discussion-verification-flow.md) | [API jobs](../../services/api/src/antagonist_api/jobs/README.md) |
| Interpret evidence | [Facts and statistical context](../architecture/argument-verification-flow.md) | [Response contracts](../../packages/contracts/README.md) |

Use the [release guide](../milestones/ms5/README.md) to see which paths have been exercised. Earlier Evidence Forum prototypes are retained as [design history](../archive/README.md).
