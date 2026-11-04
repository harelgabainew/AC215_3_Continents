# MS3 living audit

Harel, Martin and Pam independently review the same pinned plan, finish their own
audits, then commit, push and share them. Once all three are shared, we meet to
compare the reasoning, discuss disagreements and record decisions for the shared
plan. [Harel's audit](audit-harel.md) is finished; its observations and closing summary
are preserved. Martin's and Pam's audits remain independent, and their status or
findings are not inferred here.

After finishing, Harel explicitly requested the [November 4 plan draft](../PLAN_ms3_v2.md).
It was published as [f1ca95c](https://github.com/harelgabainew/AC215_3_Continents/commit/f1ca95c980204439a7258d7d0b641edbd41e0105).
That derivative draft is an input to later team discussion, not a replacement for
the pinned review target or evidence of all three teammates' agreement. The plan-only
commit does not contain Harel's completed audit; share that audit's exact finished
version from the later documentation publication.

## Shared review version

- **Plan:** [November 3 revised MS3 draft](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/docs/milestones/ms3/PLAN_ms3.md).
- **Repository path:** `docs/milestones/ms3/PLAN_ms3.md`.
- **Pinned commit:** `7e1eab07bfe02373d790da2467838245cfef8327`.
- **Version check:** The plan had no uncommitted edits when this audit was created.
- **Selection:** The project owner selected this revised draft for review. The older
  `../PLAN.md` is not the target of this audit.

Read the commit-pinned link, even if the working plan later changes. Locally, use:

```sh
git show 7e1eab07bfe02373d790da2467838245cfef8327:docs/milestones/ms3/PLAN_ms3.md
```

All three audits use this version. Keep the plan and implementation unchanged
during individual review. Cite later evidence with its own source, commit and date
so it remains distinguishable from the review baseline.

## Open your audit

| Teammate | Personal audit | Stable item ID prefix |
|---|---|---|
| Harel | [audit-harel.md](audit-harel.md) | `R1` |
| Martin | [audit-martin.md](audit-martin.md) | `R2` |
| Pam | [audit-pam.md](audit-pam.md) | `R3` |

Names are verified against the [team roster](../../../team/README.md). The prefixes
are only for stable item IDs; use people's names when discussing their reviews.

Each file starts with personalized operating instructions. No separate prompt or
README is needed to begin. Read the pinned plan yourself and leave the other two
audits closed until everyone has finished and shared theirs. Work in any order,
alone or with an agent, and edit only your own audit. Change its status to
`In progress` when the first observation is recorded.

Before editing, start a focused branch from the shared branch containing this
folder. For Harel, run `git switch -c audit/ms3-harel`; Martin and Pam use
`audit/ms3-martin` and `audit/ms3-pam` respectively.

Say **“finished”** when ready to close your individual audit. Review open items,
complete the closing summary and mark only your file `Finished`. Unresolved
questions can remain for the team. Intermediate commits are welcome, but a pushed
branch alone does not mean the audit is finished. If you reopen it, change the
status to `In progress` and share the new finished commit when ready.

## Discuss after all three finish

Share each finished audit's commit-specific link. Once all three are available,
record the submitted versions in [team-discussion.md](team-discussion.md).
An agent may then group related points into an agenda, linking the original item
IDs and preserving the reasoning behind competing views and corrections. Include
concerns raised by only one person. Silence is not agreement.

Meet to compare the reasoning and discuss disagreements. Individual summaries and
an agent's grouping are inputs, not team decisions. Record the actual decisions,
rationale, resulting plan edits and follow-up owners. Reconcile the derivative
November 4 draft with the decisions actually recorded. Retain the pinned baseline
and original audits; do not backfill agreement into them.

## Submit your file

From the repository root on your audit branch, Harel runs the commands below.
Martin uses `audit-martin.md` and a commit message naming Martin; Pam uses
`audit-pam.md` and a commit message naming Pam.

```sh
git add -- docs/milestones/ms3/audit/audit-harel.md
git diff --cached
git commit -m "docs: finish Harel MS3 audit"
git push -u origin HEAD
git rev-parse HEAD
```

Before committing, ensure the staged diff contains only your own audit.
Share your name, branch and full commit hash, plus your file permalink:
`https://github.com/harelgabainew/AC215_3_Continents/blob/COMMIT/docs/milestones/ms3/audit/audit-harel.md`
(replace `COMMIT` and use your own filename). Do not push directly to `main` or
change another person's audit. The permalink lets the team read your exact finished
version without waiting for a merge.
