# Accounts, evidence-linked discussion, moderation

> **Sign-in implemented; application profiles/discussion/moderation deferred** · Tracker: FUT-008 · Cloud auth owner: Pam

**Eventual role:** Gated on public-deployment, privacy, retention, and abuse controls (REQ-UI-005, REQ-NFR-011).

Firebase Google sign-in and API token/email-allowlist enforcement are implemented
in the [auth stack](../../../services/auth/pulumi/README.md),
[frontend](../../../apps/web/README.md) and
[API](../../../services/api/README.md). The
[November 11 deployment record](../../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
includes hosted sign-in and rejected unauthenticated API access.

This access gate is not a persistent profile, saved analysis, discussion database
or moderation system. Those features remain deferred and require their own owner,
privacy/retention design, tests and acceptance evidence. The discussion UI remains
a demo and the discussion API returns 501.
