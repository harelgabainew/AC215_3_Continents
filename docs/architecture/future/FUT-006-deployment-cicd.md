# Deployment, CI/CD, monitoring, promotion/rollback

> **Partly implemented foundation; proposed MS3 cloud work** · Tracker: FUT-006 · Cloud owner proposed by Harel: Pam

The repository already has real [application CI](../../../.github/workflows/test.yml)
and [training-environment checks](../../../.github/workflows/reranker-training.yml).
These build containers and run executable backend, frontend, browser, integration
and security checks. See the [test guide](../../../tests/README.md). The original
claim that workflows did not exist and tests were comment-only is superseded.

Local Compose operation, locks and health/job-completion checks are implemented.
They do not establish a serverless training run or deployed model endpoint.

The [MS3 cloud plan](../../milestones/ms3/PLAN_ms3_v2.md#11-training-cloud-serving-and-operational-handoff)
proposes tracked Vertex training, an automated preparation/training/evaluation
workflow, Cloud Run ERE serving, monitoring and artifact/revision rollback.
These are required planned engineering work; Pam owns cloud deployment while
Harel/Martin supply the application/model code and contracts. Automatic
retraining and broader infrastructure remain outside that minimum.

REQ-OPS-009 and REQ-NFR-011 retain their broader lifecycle intent. Current
credential/access instructions belong in the [runtime runbooks](../../../infra/runbooks/README.md),
not historical repository-token setup advice. No cloud completion or teammate
sign-off is asserted here.
