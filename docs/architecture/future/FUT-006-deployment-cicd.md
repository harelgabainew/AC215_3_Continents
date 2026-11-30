# Deployment, CI/CD, monitoring, promotion/rollback

> **Cloud deployment/workflow implemented; training and operational gates remain** · Tracker: FUT-006 · Cloud owner: Pam

The repository already has real [application CI](../../../.github/workflows/test.yml)
and [training-environment checks](../../../.github/workflows/reranker-training.yml).
These build containers and run executable backend, frontend, browser, integration
and security checks. See the [test guide](../../../tests/README.md). The original
claim that workflows did not exist and tests were comment-only is superseded.

Local Compose operation, locks and health/job-completion checks are implemented.
They do not establish a serverless training run or deployed model endpoint.

Pulumi now defines [data/Chroma](../../../services/data/pulumi/README.md),
[RAG](../../../services/rag_api/pulumi/README.md),
[ERE](../../../services/ere/pulumi/README.md),
[auth](../../../services/auth/pulumi/README.md),
[API](../../../services/api/pulumi/README.md) and
[web Hosting](../../../apps/pulumi/README.md). The Vertex ERE pipeline that
prepared a snapshot, fitted predictor selection and validated a GCS serving bundle
was removed on November 30, 2026; ERE now fits on demand.

The [November 11 evidence](../../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
records actual cloud services, ingestion, sign-in, live factual API checks,
correlated Cloud Logging and a successful ERE pipeline. The cloud reranker is off.
This is not a MiniLM training run or held-out forecasting evaluation.
The [MS3 cloud plan](../../milestones/ms3/PLAN_ms3_v2.md#11-training-cloud-serving-and-operational-handoff)
still has open W&B/Vertex MiniLM training, trained cloud-reranker delivery,
dashboards/alerts, rollback/recovery acceptance and an integrated cloud ERE request.
Automatic retraining remains outside the proposed minimum.

REQ-OPS-009 and REQ-NFR-011 retain their broader lifecycle intent. Current
credential/access instructions belong in the [runtime runbooks](../../../infra/runbooks/README.md),
not historical repository-token setup advice. These implemented slices do not
establish complete MS3 acceptance or teammate sign-off.
