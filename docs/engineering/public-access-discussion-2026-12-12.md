# Public access and Discussion demonstration - December 12, 2026

Status: implementation and local verification; hosted release checks are recorded separately after publication.

## Scope

Harel requested public repository visibility, Google sign-in beyond the existing
email allowlist, an explanation of missing Discussion reports and a clearer demo.
The GitHub repository was changed to public and its unauthenticated REST metadata
confirmed `private=false`. No saved user sessions were made public.

The auth stack now exports `accessPolicy`. The checked-in hosted configuration is
`public`; other deployments default to `allowlist`. The API always checks the
Firebase signature, project, expiry, Google provider and verified nonempty email.
Public mode skips only email-list membership. The verified UID still owns each
Claim/Discussion session. Invalid policy names fail configuration. Existing
allowlist configuration remains available for rollback. Auth deployment refreshes
the API, and GKE inherits its environment through the existing release workflow.

## Why a report can be missing

Generation and acceptance are separate steps. `generate_role` validates the
structured report and its citations, then applies `semantic_safeguards` before
returning completed prose. If a report fails, the result retains a rejection code
and the factual checks; rejected generated text is not retained in the public
receipt. The arbiter depends on both cases and can be withheld when either fails.

The old inflation example had `uncited_number_rejected`: at least one narrative
number did not match the evidence cited by that narrative under the permitted
display rules. The receipt alone cannot identify the rejected sentence or number.
It is not proof that a factual data lookup failed or that every rejection is a
hallucination. A subsequent candidate hit `inference_kind_upgrade_rejected`, the
narrow wording check for causal language with a non-causal extracted link. That
check is a conservative pattern guard, not a general semantic judge.

The UI now explains numerical-citation rejection, mismatched causal wording,
other evidence/format rejections and unavailable dependent comparisons separately.
It continues to expose completed factual results. No generation prompt, threshold,
report guard, verdict, model or retry policy changed.

## Demonstration comparison

The pre-change five-contribution PCE/industrial-production example completed all
report stages in a fresh hosted run, but low stance confidence excluded its
opposing comment from either case. Its opposing report was the deterministic
no-assigned-case response. Clearer five-contribution wording assigned both sides,
but the arbiter was rejected by the causal-wording guard; attribution limitations
also remained. These are development observations, not independent model accuracy.

The shorter candidate has three contributions: an explicitly causal post about
March-April 2020 spending/production, an agreeing reply and a direct contradictory
production claim. The illustration deliberately separates support/refutation of
individual facts from causation, which the historical model does not establish.
A fresh hosted run completed all three reports with three supported facts and
one refuted fact, plus statistical context for the post. The arbiter explicitly
kept causation unassessed. One agreeing reply had uncertain stance assignment, so
the job remained `partial`; its supported fact was still retained. This is a
bounded development example, not a guarantee of repeatability or general accuracy. Old History entries remain original
saved results; changing Load example never rewrites them. The landing page's
December 1 saved sample remains dated historical evidence.

## Local verification

- Full API Docker lane: 5,685 tests passed, including public/allowlisted access,
  token failures and existing session-ownership tests. Providers were offline.
- Auth Pulumi mocks: 13 tests passed; API Pulumi mocks: 8 tests passed.
- Frontend contracts, format, lint, types, build and 229 unit/render tests passed.
  Browser tests initially caught three assumptions about the former five-source
  example; their expected input count was updated without changing limits or
  acceptance rules. Discussion, paste and report regressions then passed (36
  desktop/mobile tests across the final targeted runs).
- Earlier targeted desktop/mobile regression: 26 tests passed, including
  withheld-report explanations and saved-result compatibility.

Local raw observations are in the isolated worktree's ignored
`artifacts/public-access/` directory. They are not production dependencies.
