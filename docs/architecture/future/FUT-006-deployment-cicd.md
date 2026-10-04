# Deployment, CI/CD, monitoring, promotion/rollback

> **TODO — Future milestone** · Tracker: FUT-006 (DEFERRED) · Candidate owner: Pam

**Eventual role:** Later course infrastructure requirements, reconciled with the then-current rubric (REQ-OPS-009, REQ-NFR-011). This covers CI/CD, image builds, artifact promotion/rollback, and deployment automation.

**GitHub Actions:** no `.github/workflows/` directory exists yet; create it only together with a real workflow file. Harel owns the repository controls. Pushing workflow files requires the GitHub `workflow` token scope, so grant it only at that point. During MS2, a minimal test-check workflow (MS2-001, "configure available review/check controls") is optional and a team decision. Don't enable a CI job that runs pytest until real tests exist; the current test files are comment-only, and pytest exits with "no tests collected".

Not part of MS2. Promote only with an owner, scope, data, tests, and the current milestone rubric (Tracker §10).
