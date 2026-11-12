# Operating runbooks

- [Startup](startup.md): complete local stack, ports, health and readiness.
- [Troubleshooting](troubleshooting.md): common failures and recovery.
- [Credentials](credentials.md): server-side key setup and handling.
- [Shared preview](share-preview.md): the existing OpenAI Sites link, temporary backend connection and restart procedure.
- [Index/model recovery](restore.md): rebuilding generated state and locating model instructions.
- [Internal ERE service](../../services/ere/README.md): optional profile, verified read-only bundle, readiness and exact-profile diagnostics.
- Cloud deployment and operations: [data](../../services/data/pulumi/README.md),
  [RAG](../../services/rag_api/pulumi/README.md),
  [ERE](../../services/ere/pulumi/README.md),
  [auth](../../services/auth/pulumi/README.md),
  [API](../../services/api/pulumi/README.md) and
  [web](../../apps/pulumi/README.md). The
  [November 11 evidence](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
  records deployment, API/RAG log access and an ERE snapshot/select/validate run;
  it is not a new verification or independent DVC restore.

For MS3, Pam owns cloud deployment; Harel and Martin share the remaining
implementation and supply the application/model handoff. See the
[MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md). The separate
[Vertex/W&B training guide](../../experiments/pam/reranker-vertex-ai/README.md)
records six completed runs and their reproduction commands. Dashboards/alerts
and cloud reranker promotion remain unfinished. The runbooks and stack
guides distinguish local operation, implemented cloud procedures and dated
evidence; they do not establish a new independent full-stack setup rehearsal.
