# Operating runbooks

- [Startup](startup.md): complete local stack, ports, health and readiness.
- [Troubleshooting](troubleshooting.md): common failures and recovery.
- [Credentials](credentials.md): server-side key setup and handling.
- [Shared preview](share-preview.md): the existing OpenAI Sites link, temporary backend connection and restart procedure.
- [Index/model recovery](restore.md): rebuilding generated state and locating model instructions.
- [Internal ERE service](../../services/ere/README.md): optional profile, verified read-only bundle, readiness and exact-profile diagnostics; cloud artifact publication/recovery remains pending.

For MS3, Pam owns cloud deployment; Harel and Martin share the remaining
implementation and supply the application/model handoff. See the
[MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md). Cloud training, deployment
and monitoring runbooks will be added with their working commands. The existing
runbooks cover local operation and dated recovery evidence; they do not establish
a new independent full-stack setup rehearsal.
